"""Regional craft fair placement quotes, grouped by craft category."""


def _margin():
    crates, gross = ("col", 0, 2), ("col", 0, 3)
    rent, setup = ("col", 1, 2), ("col", 1, 3)
    days, change, entry = ("col", 2, 1), ("col", 2, 2), ("col", 2, 3)
    trip, handling, storage = ("col", 3, 1), ("col", 3, 2), ("col", 3, 3)

    daily = ("-", gross, ("+", rent, change))
    fair = ("-", ("*", days, daily), ("+", setup, entry))
    per_crate = ("+", handling, ("*", ("-", days, 1), storage))
    freight = ("+", trip, ("*", crates, per_crate))
    return "-", fair, freight


def generate(seed, n):
    """Return sellers, physical pitches, fair dates and shuttle quotes."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")

    # Fixed integer recurrence and range mapping for reproducible draws.
    state = seed & 0xFFFFFFFF

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return (state * limit) >> 32

    # Larger displays generally carry more crates and more daily stock.
    display_sizes = (0, 1, 1, 2, 3, 4)
    sellers = []
    for _ in range(n):
        craft = draw(len(display_sizes))
        size = display_sizes[craft] + draw(3)
        width = 120 + 30 * size
        crates = 2 + size + draw(5)
        gross = 100 * (55 + 8 * size + draw(85))
        sellers.append((craft + 1, width, crates, gross))

    # Each venue supplies a common location premium and up to twenty pitches.
    pitch_count = (n + 1) // 2
    venue_count = (pitch_count + 19) // 20
    premiums = tuple(draw(12) for _ in range(venue_count))
    pitches = []
    for i in range(pitch_count):
        site = i % venue_count
        size = draw(8)
        rent = 100 * (24 + 6 * size + premiums[site] + draw(6))
        setup = 100 * (5 + 4 * draw(5))
        pitches.append((120 + 30 * size, site + 1, rent, setup))

    # A date can carry a daily discount or surcharge and one entry charge.
    dates = []
    for i in range((n + 7) // 8):
        site = i % venue_count
        days = (1, 1, 2, 2, 2, 3)[draw(6)]
        change = 100 * (draw(19) - 5)
        entry = 100 * (6 + draw(15))
        dates.append((site + 1, days, change, entry))

    # Regional providers quote one round trip plus per-crate charges.
    shuttles = []
    for _ in range((n + 31) // 32):
        capacity = 4 + 2 * draw(7)
        trip = 100 * (8 + capacity + draw(8))
        shuttles.append((capacity, trip, 25 * (2 + draw(7)), 25 * draw(5)))

    tables = tuple(sellers), tuple(pitches), tuple(dates), tuple(shuttles)
    edges = ((0, 1, "<=", 0), (1, 1, "==", 0), (0, 2, "<=", 0))
    return tables, edges, 0, _margin()
