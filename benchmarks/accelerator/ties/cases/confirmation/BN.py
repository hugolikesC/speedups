import random
from datetime import date, timedelta


TITLE = "Weekend market stall reservations by unloading time"
DESCRIPTION = (
    "Shuffled reservations for numbered stalls are ordered by market date and "
    "then by the booked unloading time, keeping import order within each window."
)


def make(n, seed):
    rng = random.Random(seed)
    saturday = date.fromisocalendar(2028, rng.randint(1, 52), 6)
    rows = []
    day = 0
    while len(rows) < n:
        week, offset = divmod(day, 2)
        market_date = (saturday + timedelta(weeks=week, days=offset)).isoformat()
        remaining = n - len(rows)
        # Leave at least 16 bookings for the next market day if one is needed.
        count = remaining if remaining <= 48 else rng.randint(24, min(48, remaining - 16))
        for stall in rng.sample(range(1, 49), count):
            minute = rng.randrange(6 * 60, 8 * 60, 15)
            rows.append((market_date, stall, minute))
        day += 1
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[2]


def limit(n):
    return max(1, n // 10)
