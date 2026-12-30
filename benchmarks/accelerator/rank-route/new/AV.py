import random


TITLE = "Public piano tune-ups before booked performances"
DESCRIPTION = (
    "Choose up to four public pianos for the next tuning round, earliest "
    "performance date first. For bookings on the same day, prioritize the "
    "largest absolute pitch error in cents across three registers and keep "
    "request order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    requests = []
    for number in range(1, n + 1):
        days_until_booking = rng.randint(1, 28)
        # Signed deviations from the target pitch in each register.
        middle = rng.randint(-16, 12)
        low = middle + rng.randint(-6, 6)
        high = middle + rng.randint(-6, 6)
        ticket = f"TUNE-{number:04d}"
        requests.append((days_until_booking, low, middle, high, ticket))
    return tuple(requests)


def primary(row):
    return row[0]


def secondary(row):
    return -max(abs(row[1]), abs(row[2]), abs(row[3]))


def limit(n):
    return min(4, n)
