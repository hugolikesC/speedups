"""Cross warehouse pick plans with layout, work rate and roster scenarios."""

from random import Random


def _columns(table):
    return tuple(("col", table, k) for k in range(4))


def _balance():
    tours, aisles, stops, units = _columns(0)
    approach, bays, pitch, connector = _columns(1)
    pace, first, extra, handoff = _columns(2)
    pickers, shift, breaks, setup = _columns(3)

    run = ("*", bays, pitch)
    crossings = ("*", ("-", aisles, 1), connector)
    route = ("+", ("*", 2, approach), ("+", ("*", aisles, run), crossings))
    picking = ("+", ("*", stops, first), ("*", ("-", units, stops), extra))
    tour = ("+", ("*", route, pace), ("+", picking, handoff))
    minutes = ("-", ("-", shift, breaks), setup)
    capacity = ("*", ("*", 600, pickers), minutes)
    return ("-", capacity, ("*", tours, tour))


def generate(seed, n):
    """Return four independent pools and a signed balance in person-deciseconds."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    rng = Random(seed)

    # A wave repeats one pick group profile across its cart tours.
    waves = []
    for _ in range(n):
        aisles = rng.randint(2, 8)
        stops = rng.randint(2 * aisles, 5 * aisles)
        units = stops + rng.randint(0, 2 * stops)
        waves.append((rng.randint(70, 220), aisles, stops, units))

    # Layout dimensions are in metres, apart from the count of rack bays.
    layouts = []
    for _ in range((n + 7) // 8):
        pitch = rng.choice((2, 2, 3))
        bays = rng.randint(12, 60 // pitch)
        layouts.append((rng.randint(6, 32), bays, pitch, rng.randint(4, 8)))

    # A first unit at a stop includes locating and scanning the item.
    rates = []
    for _ in range((n + 1) // 2):
        extra = rng.randint(10, 30)
        first = extra + rng.randint(40, 80)
        rates.append((rng.randint(7, 13), first, extra, 10 * rng.randint(30, 75)))

    # Each worker loses the same break and setup minutes from the shift.
    rosters = []
    for _ in range((n + 3) // 4):
        shift = rng.choice((360, 390, 420, 450, 480))
        breaks = rng.choice((20, 30) if shift <= 390 else (30, 40, 45))
        rosters.append((rng.randint(2, 6), shift, breaks, rng.randint(10, 25)))

    tables = (tuple(waves), tuple(layouts), tuple(rates), tuple(rosters))
    return tables, _balance()
