"""Scenario costs for a lighting depot handling large event reservations."""

from random import Random


def _reservation(rng):
    stops = rng.choice((1, 1, 1, 2, 2, 3, 4))
    kits = 4 * (rng.randint(4, 8) + stops - 1)
    days = rng.choice((1, 1, 1, 2, 2, 3, 4, 5, 7))
    km = rng.randint(8, 60) + sum(rng.randint(3, 18) for _ in range(stops - 1))
    return kits, days, stops, km


def _inventory(rng):
    ready = rng.randint(4, 12)
    standby = rng.randint(0, 12 - ready)
    daily_cost = 25 * rng.randint(12, 24)
    prep_cost = 25 * rng.randint(8, 20) + 50 * standby
    return ready, standby, daily_cost, prep_cost


def _supplier(rng):
    first = 100 * rng.randint(15, 35)
    extra = first * rng.choice((45, 50, 60, 70, 75)) // 100
    inspection = 25 * rng.randint(4, 12)
    depot_delivery = 100 * rng.randint(20, 70)
    return first, extra, inspection, depot_delivery


def _carrier(rng):
    dispatch = 100 * rng.randint(25, 60)
    per_km = 5 * rng.randint(12, 30)
    per_stop = 100 * rng.randint(7, 24)
    per_kit = 25 * rng.randint(2, 12)
    return dispatch, per_km, per_stop, per_kit


def _fields(table):
    return tuple(("col", table, k) for k in range(4))


def _cost():
    kits, days, stops, km = _fields(0)
    ready, standby, daily, prep = _fields(1)
    first, extra, inspection, inbound = _fields(2)
    dispatch, per_km, per_stop, per_kit = _fields(3)

    owned = ("+", ready, standby)
    internal = ("+", ("*", owned, ("*", days, daily)), ("*", standby, prep))
    # All bookings require at least 16 kits and the depot owns only 12.
    rate = ("+", ("+", first, inspection), ("*", ("-", days, 1), extra))
    partner = ("+", inbound, ("*", ("-", kits, owned), rate))
    travel = ("+", dispatch, ("*", km, per_km))
    handling = ("+", ("*", stops, per_stop), ("*", kits, per_kit))
    transport = ("*", 2, ("+", travel, handling))
    return ("+", ("+", internal, partner), transport)


def generate(seed, n):
    """Return independent scenario tables and a per-booking cost in cents."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    tables = (
        tuple(_reservation(rng) for _ in range(n)),
        tuple(_inventory(rng) for _ in range((n + 3) // 4)),
        tuple(_supplier(rng) for _ in range((n + 15) // 16)),
        tuple(_carrier(rng) for _ in range((n + 7) // 8)),
    )
    return tables, _cost()
