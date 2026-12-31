"""Optional excursions before the homebound coach leaves a resort."""


def generate(seed, n):
    """Build a timetable study for n travelling parties."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")

    # Draw from the high bits of a fixed integer recurrence.
    state = (seed * 0x9E3779B1) & 0xFFFFFFFF

    def choose(count):
        nonlocal state
        state = (1_664_525 * state + 1_013_904_223) & 0xFFFFFFFF
        return (state * count) >> 32

    services = []
    parties = []
    for ref in range(n):
        if ref % 12 == 0:
            trip = len(services)
            route = trip // 6
            leaves = 960 + 15 * choose(17)
            closes = leaves - 5 * (1 + choose(3))
            services.append((route, trip, closes, leaves))
        adults = 1 + choose(2)
        children = choose(3) if choose(3) == 0 else 0
        parties.append((ref, adults, children, trip))

    afternoon = []
    for tour in range((n + 63) // 64):
        briefing = 750 + 15 * choose(10)
        back = briefing + 135 + 15 * choose(8)
        ready = back + 5 * (1 + choose(4))
        afternoon.append((tour, briefing, back, ready))

    morning = []
    for tour in range((n + 47) // 48):
        start = 480 + 15 * choose(10)
        back = start + 90 + 15 * choose(9)
        # Protect 45 minutes for lunch as well as the transfer walk.
        ready = back + 45 + 5 * (1 + choose(3))
        morning.append((tour, start, back, ready))

    tables = tuple(map(tuple, (services, parties, afternoon, morning)))
    edges = ((0, 1, "==", 3), (0, 2, ">", 3), (2, 1, ">=", 3))
    people = ("+", ("col", 1, 1), ("col", 1, 2))
    first_wait = ("-", ("col", 2, 1), ("col", 3, 3))
    last_wait = ("-", ("col", 0, 3), ("col", 2, 3))
    expr = ("*", people, ("+", first_wait, last_wait))
    return tables, edges, 0, expr
