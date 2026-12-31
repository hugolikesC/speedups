"""Seed and tray alternatives for a nursery sowing run."""

from random import Random


def _inventory(rng, n, groups, limit, weights):
    lots = []
    per_group = min(limit, n // groups)
    for group in range(groups):
        for _ in range(rng.randint(1, per_group)):
            lots.append((rng.choice(weights), rng.randrange(8), group, len(lots)))

    # Each inventory group has a primary lot with at least one booked slot.
    # Backup lots can be awaiting a booking.
    slots = []
    per_lot = min(3, n // len(lots))
    previous = None
    for _, _, group, serial in lots:
        minimum = 1 if group != previous else 0
        bookings = rng.randint(minimum, per_lot)
        for position in rng.sample(range(12), bookings):
            machine, shift = divmod(position, 3)
            slots.append((rng.choice((1, 1, 2)), serial, machine, shift))
        previous = group
    return tuple(lots), tuple(slots)


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 <= n <= 8192")
    rng = Random(seed)
    orders_per_variety = rng.randint(10, 18)
    orders_per_bay = rng.randint(60, 90)
    varieties = (n + orders_per_variety - 1) // orders_per_variety
    bays = (n + orders_per_bay - 1) // orders_per_bay
    formats = min(4, varieties)

    # Every variety has a usual tray format. Each bay has its own stock.
    orders = []
    for _ in range(n):
        variety = rng.randrange(varieties)
        bay = rng.randrange(bays)
        pool = bay * formats + variety % formats
        orders.append((rng.choice((1, 1, 1, 2)), variety, pool, bay))

    seeds, treatments = _inventory(rng, n, varieties, 4, (-2, -1, 0, 1, 1, 2))
    trays, washes = _inventory(rng, n, bays * formats, 6, (1, 1, 2))
    tables = (tuple(orders), seeds, treatments, trays, washes)
    edges = ((0, 1, 2), (1, 3, 1), (0, 2, 2), (3, 3, 1))
    return tables, edges, 3
