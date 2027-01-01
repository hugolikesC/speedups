"""Quote a road crew's barrier inspections in cents.

Each stop is at a numbered marker, spaced 100 metres apart from the yard.
The tariff charges a site fee and mileage at every stop. From the first
remote marker onward it also charges a premium on the square of the full
distance in marker units.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    first = rng.randint(4, 60)
    past_last = first + n
    margin = (n + 1) // 3
    remote_from = first + rng.randint(margin, n - margin)
    site_fee = 100 * rng.randint(30, 110)
    haul_rate = rng.randint(40, 130)
    remote_rate = rng.randint(1, 4)
    return first, past_last, remote_from, site_fee, haul_rate, remote_rate


def total(first, past_last, remote_from, site_fee, haul_rate, remote_rate):
    cents = 0
    for marker in range(first, past_last):
        if marker < remote_from:
            cents += site_fee + haul_rate * marker
        else:
            cents += site_fee + haul_rate * marker + remote_rate * marker**2
    return cents


def check(first, past_last, remote_from, site_fee, haul_rate, remote_rate):
    # Pair the endpoints to sum mileage. Subtract two sums of squares
    # to isolate the part of the route that carries a remote premium.
    stops = past_last - first
    last = past_last - 1
    mileage = stops * (first + last) // 2
    local_end = min(past_last, max(first, remote_from)) - 1
    all_squares = last * (last + 1) * (2 * last + 1) // 6
    local_squares = local_end * (local_end + 1) * (2 * local_end + 1) // 6
    premium = (all_squares - local_squares) * remote_rate
    return stops * site_fee + mileage * haul_rate + premium
