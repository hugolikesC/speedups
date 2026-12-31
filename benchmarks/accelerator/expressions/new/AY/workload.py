"""Community garden seed orders and alternative nursery sessions."""

from random import Random


# Nominal seeds per packet and planting spaces per bed for each crop code.
_CROPS = ((25, 8), (30, 12), (50, 20), (40, 16), (20, 6), (80, 32),
          (60, 24), (35, 10), (45, 18), (15, 5))


def _request(rng, crops):
    crop = rng.randrange(crops)
    seeds, spaces = _CROPS[crop]
    beds = rng.randint(1, 6)
    per_bed = spaces + rng.choice((-1, 0, 0, 0, 1))
    # The initial order budgets three usable plants per four nominal seeds.
    packets = (4 * beds * per_bed + 3 * seeds - 1) // (3 * seeds)
    return crop, packets, beds, per_bed


def _lot(rng, crop, vendors):
    nominal = _CROPS[crop][0]
    packet = nominal + rng.choice((-5, 0, 0, 0, 5))
    germination = rng.randint(72, 98)
    return rng.randrange(vendors), crop, packet, germination


def _delivery(rng, vendor):
    dispatch = rng.randint(0, 30)
    travel = rng.randint(1, 6)
    return dispatch, travel, vendor, dispatch + travel


def _session(rng, day):
    spares_per_bed = rng.choice((0, 1, 1, 2))
    survival = rng.randint(88, 98) - 3 * spares_per_bed
    communal = rng.choice((0, 0, 2, 4, 6))
    return day, survival, spares_per_bed, communal


def _balance():
    _, packs, beds, spaces = (("col", 0, k) for k in range(4))
    _, _, seeds, germination = (("col", 1, k) for k in range(4))
    _, survival, spares, communal = (("col", 3, k) for k in range(4))
    supply = ("*", ("*", packs, seeds), ("*", germination, survival))
    demand = ("+", ("*", beds, ("+", spaces, spares)), communal)
    return "-", supply, ("*", 10_000, demand)


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer from 1 through 8192")
    rng = Random(seed)
    lot_count = (n + 2) // 3
    crops = min(len(_CROPS), lot_count)
    vendors = (lot_count + 5) // 6
    orders = tuple(_request(rng, crops) for _ in range(n))
    lots = tuple(_lot(rng, i % crops, vendors) for i in range(lot_count))
    deliveries = tuple(_delivery(rng, i % vendors) for i in range((n + 1) // 2))
    # The final volunteer session is held on day 40. Earlier dates vary.
    sessions = tuple(_session(rng, rng.randint(5, 39)) for _ in range((n - 1) // 5))
    sessions += (_session(rng, 40),)
    edges = ((0, 0, "==", 1), (1, 0, "==", 2), (2, 3, "<", 0))
    return (orders, lots, deliveries, sessions), edges, 0, _balance()
