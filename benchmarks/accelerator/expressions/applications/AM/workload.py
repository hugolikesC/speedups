"""Feasible round-trip bookings for concert equipment."""

from random import Random


# Load mass cannot exceed truck payload. Drivers work for a particular
# rental fleet and unloading packages are quoted for one venue.
_EDGES = ((0, 1, "<=", 0), (1, 1, "==", 0), (0, 0, "==", 0))

_ROAD = ("*", ("*", 2, ("col", 0, 2)), ("+", ("col", 1, 3), ("col", 2, 3)))
_SHIFT = ("*", ("col", 2, 1), ("col", 2, 2))
_UNLOAD = ("*", ("*", ("col", 3, 1), ("col", 3, 2)), ("col", 3, 3))
_MARGIN = ("-", ("col", 0, 3),
           ("+", ("+", ("col", 1, 2), _ROAD), ("+", _SHIFT, _UNLOAD)))


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")
    bits = Random(seed).getrandbits

    def draw(limit):
        return (bits(32) * limit) >> 32

    def shuffled(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    def account(i, size):
        # Give every venue and fleet coverage before adding competing offers.
        return i if i < size else draw(size)

    venues = (n + 7) // 8
    fleets = (n + 11) // 12
    wages = [3000 + 100 * draw(17) for _ in range(venues)]
    premium = [draw(7) for _ in range(fleets)]

    loads = []
    for i in range(n):
        venue = account(i, venues)
        kg = 250 * (3 + draw(20))
        km = 15 + draw(166)
        # The advance budget assumes nine person-hours of local unloading.
        budget = 39000 + 3 * kg + 150 * km + 9 * wages[venue] + 2000 * (draw(15) - 7)
        loads.append((venue, kg, km, budget))

    trucks = []
    models = (1000, 1500, 2000, 2000, 3000, 3000, 4000, 5000, 6000)
    for i in range((3 * n + 3) // 4):
        fleet = account(i, fleets)
        # Reserve one large truck so that every manifest can travel.
        payload = models[-1] if i == 0 else models[draw(len(models))]
        fixed = 6500 + 2 * payload + 500 * premium[fleet]
        rate = 20 + payload // 100 + 2 * premium[fleet]
        trucks.append((payload, fleet, fixed, rate))

    drivers = []
    for i in range(n):
        fleet = account(i, fleets)
        hourly = 2400 + 100 * (premium[fleet] + draw(7))
        drivers.append((fleet, 9 + draw(3), hourly, 8 + draw(11)))

    crews = []
    for i in range((n + 1) // 2):
        venue = account(i, venues)
        crews.append((venue, 2 + draw(3), 2 + draw(3), wages[venue] + 100 * draw(5)))

    tables = tuple(shuffled(rows) for rows in (loads, trucks, drivers, crews))
    return tables, _EDGES, 0, _MARGIN
