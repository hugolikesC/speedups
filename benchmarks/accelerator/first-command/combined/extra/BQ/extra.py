"""Two boat hire budgets in cents for growing fleets and kayak deliveries."""

from random import Random as _Random


def _berths(seed):
    rng = _Random(2 * seed)
    fleet = rng.randint(12, 36)
    capacity = fleet + rng.randint(5, 12)
    growth = rng.randint(1, 3)
    closed = rng.randint(3, 7)
    start = rng.randint(2, 6)
    finish = start + rng.randint(1, 4)
    rent = rng.randint(1500, 3500)
    return fleet, capacity, growth, closed, start, finish, rent


def curve(seed, n):
    """Price weekly overflow berths during fleet expansion and pier repairs."""
    fleet, capacity, growth, closed, start, finish, rent = _berths(seed)

    def overflow(places):
        gap = fleet - places
        extra = ("+", ("*", growth, "x"), gap)
        return ("if", ">", 0, growth, gap, extra, 0)

    # Both endpoint weeks require the reduced berth allocation.
    boats = ("if", "<=", 1, -start - finish, start * finish,
             overflow(capacity - closed), overflow(capacity))
    return n, ("*", rent, boats)


def curve_direct(seed, n):
    """Rent a place for each boat that cannot fit at the home pier."""
    fleet, capacity, growth, closed, start, finish, rent = _berths(seed)
    total = 0
    for week in range(n):
        available = capacity
        if start <= week <= finish:
            available -= closed
        total += max(0, fleet - available) * rent
        fleet += growth
    return total


def _deliveries(seed):
    rng = _Random(2 * seed + 1)
    kayaks = rng.randint(4, 13)
    extra = rng.randint(1, 3)
    trailer = rng.choice((5, 6, 8, 10))
    distance = rng.randint(2, 9)
    spacing = rng.randint(1, 4)
    handling = rng.randint(75, 180)
    dispatch = rng.randint(500, 1200)
    per_km = rng.randint(65, 110)
    return kayaks, extra, trailer, distance, spacing, handling, dispatch, per_km


def rounded(seed, n):
    """Supply increasingly large kayak orders to successively farther docks."""
    count, extra, size, km, spacing, handling, dispatch, rate = _deliveries(seed)
    # Each load needs its own round trip, even a partly filled last trailer.
    trip = dispatch + 2 * rate * km
    c = (handling * count, handling * extra, trip, 0, 2 * rate * spacing,
         0, 0, 0, 0, 0)
    return n, extra, count + size - 1, size, c


def rounded_direct(seed, n):
    """Charge handling per kayak and dispatch plus mileage per trailer trip."""
    count, extra, size, km, spacing, handling, dispatch, rate = _deliveries(seed)
    total = 0
    for _ in range(n):
        loads, remainder = divmod(count, size)
        if remainder:
            loads += 1
        total += handling * count + loads * (dispatch + rate * (km + km))
        km += spacing
        count += extra
    return total
