"""Price bike hire, optional pannier racks and end-of-trip collection."""

from math import isqrt
from random import Random


SOURCE = (
    "sum(bike[3] + trip[0] * (bike[1] + (trip[1] - 1) * bike[2]) "
    "+ trip[2] * (rack[1] + trip[1] * rack[2] + rack[3]) "
    "+ van[1] + trip[3] * van[2] + trip[0] * van[3] "
    "for trip in trips for bike in bikes for rack in racks for van in vans)"
)


def direct(data):
    trips = data["trips"]
    bikes = data["bikes"]
    racks = data["racks"]
    vans = data["vans"]
    return sum(
        bike[3] + trip[0] * (bike[1] + (trip[1] - 1) * bike[2])
        + trip[2] * (rack[1] + trip[1] * rack[2] + rack[3])
        + van[1] + trip[3] * van[2] + trip[0] * van[3]
        for trip in trips for bike in bikes for rack in racks for van in vans
    )


def _trip(rng):
    riders = rng.choice((1, 2, 2, 2, 3, 4, 4, 5, 6, 8))
    days = rng.choice((1, 1, 1, 2, 2, 3, 4, 5, 7))
    take_rate = 2 if days == 1 else 6 if days <= 3 else 9
    fitted = sum(1 for _ in range(riders) if rng.randrange(10) < take_rate)
    # The collection van goes from the depot to the route end and back.
    road_km = 2 * rng.randint(6, 12 + 30 * days)
    return riders, days, fitted, road_km


def _bike(rng, code):
    first = rng.randint(24, 55)
    later = rng.randint(first // 2, first - 4)
    return code, first * 100, later * 100, 100 * rng.randint(0, 12)


def generate(seed, n):
    """Return trip profiles and three independent catalogs of prices in cents."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 trip profiles")
    rng = Random(seed)
    size = isqrt(n)
    trips = tuple(_trip(rng) for _ in range(n))
    bikes = tuple(_bike(rng, i) for i in range(size))
    # Offer code, fitting, daily hire, removal.
    racks = tuple(
        (i, 100 * rng.randint(0, 8), 100 * rng.randint(2, 7), 50 * rng.randint(0, 8))
        for i in range((size + 1) // 2)
    )
    # Offer code, callout, per road kilometre, per bike.
    vans = tuple(
        (i, 100 * rng.randint(15, 50), rng.randrange(40, 151, 5), 100 * rng.randint(1, 8))
        for i in range((size + 2) // 3)
    )
    return {"trips": trips, "bikes": bikes, "racks": racks, "vans": vans}
