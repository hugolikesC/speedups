"""Price feasible family trips to a one-day arts festival by train."""

from random import Random


def _program(rng, count, max_tiers):
    shows, tickets = [], []
    for show in range(count):
        start = 10 * rng.randrange(60, 134)
        duration = rng.choice((70, 90, 100, 115, 130))
        walk = rng.choice((5, 10, 15, 20))
        cutoff = start - walk - 10
        ready = start + duration + walk
        booking_fee = rng.choice((0, 100, 150, 250))
        shows.append((show, cutoff, ready, booking_fee))

        base = 100 * rng.randint(10, 35)
        youth = rng.choice((base // 2, base - 400, 600))
        for tier in range(rng.randint(1, max_tiers)):
            adult = base + 500 * tier
            tickets.append((tier, show, adult, youth + 250 * tier))
    return tuple(shows), tuple(tickets)


def _services(rng, count, first, stop, base_fare):
    # One service per timetable interval. Minutes refer to the festival station.
    rows = []
    for number in range(count):
        low = first + (stop - first) * number // count
        high = first + (stop - first) * (number + 1) // count
        minute = rng.randrange(low, high)
        peak = minute < 570 or 960 <= minute < 1140
        adult = base_fare + (200 if peak else 0)
        rows.append((number, minute, adult, adult // 2))
    return tuple(rows)


def _price():
    adults, children = ("col", 0, 2), ("col", 0, 3)
    fee = ("col", 1, 3)
    adult = ("+", ("col", 2, 2), ("+", ("col", 3, 2), ("col", 4, 2)))
    child = ("+", ("col", 2, 3), ("+", ("col", 3, 3), ("col", 4, 3)))
    return "+", fee, ("+", ("*", adults, adult), ("*", children, child))


def generate(seed, n):
    """Return enquiries, show and fare tables, their joins and the price formula."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 enquiries")
    rng = Random(seed)
    count = (n + 17) // 18
    shows, tickets = _program(rng, count, min(3, n))
    enquiries = tuple(
        (i, rng.randrange(count), rng.choice((1, 2, 2, 2, 3)), rng.choice((0, 0, 1, 1, 2, 3)))
        for i in range(n)
    )
    fare = 50 * rng.randint(9, 22)
    arrivals = _services(rng, (n + 39) // 40, 500, 1240, fare)
    departures = _services(rng, (n + 47) // 48, 700, 1430, fare)
    edges = ((0, 1, "==", 0), (1, 0, "==", 1),
             (1, 1, ">=", 1), (1, 2, "<=", 1))
    return (enquiries, shows, tickets, arrivals, departures), edges, 0, _price()
