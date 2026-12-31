"""Whole-load bids for spare space on scheduled rail services."""


def _margin():
    distance, rate, coupling = (("col", 0, k) for k in (1, 2, 3))
    wagons, tare = ("col", 2, 1), ("col", 2, 2)
    tonnes, bid, handling, fixed = (("col", 3, k) for k in range(4))
    proceeds = ("-", ("*", tonnes, ("-", bid, handling)), fixed)
    haul = ("*", ("+", tonnes, tare), ("*", distance, rate))
    return "-", proceeds, ("+", haul, ("*", wagons, coupling))


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 <= n <= 8192")
    state = seed % (1 << 64)

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) % (1 << 64)
        return state * limit >> 64

    # Alternative service agreements for the same terminal pair.
    services = tuple((code, 220 + draw(121), 2 + draw(5), 1800 + 100 * draw(35))
                     for code in range((n + 31) // 32))
    departures = []
    blocks = []
    bids = []
    # Nominal coupled length in decimetres, tare and payload in tonnes.
    designs = ((140, 21, 55), (150, 22, 60), (165, 24, 65), (180, 27, 70))
    for _ in range(n):
        service = draw(len(services))
        slots = 30 + 5 * draw(5)
        booked = slots - draw(16)
        limit = 200 + 150 * slots
        occupied = 200 + 150 * booked
        departures.append((service, limit, occupied, limit - occupied))

        length, empty, capacity = designs[draw(len(designs))]
        count = 2 + draw(11)
        blocks.append((count * length, count, count * empty, count * capacity))

        load = 40 + 10 * draw(65)
        price = 1650 + 25 * draw(55) - load // 2
        bids.append((load, price, 170 + 10 * draw(18), 5000 + 500 * draw(21)))

    tables = services, tuple(departures), tuple(blocks), tuple(bids)
    edges = ((0, 0, "==", 0), (1, 3, ">=", 0), (2, 3, ">=", 0))
    return tables, edges, 0, _margin()
