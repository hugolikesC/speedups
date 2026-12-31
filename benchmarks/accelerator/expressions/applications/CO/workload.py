"""Compare airport bus departure waves after a convention checkout."""


def generate(seed, n):
    """Return bus runs, parties, lodgings, delay scenarios and a grouped query."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer n from 1 through 8192")

    # A local integer recurrence fixes the draw sequence across Python versions.
    state = seed & ((1 << 64) - 1)

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return (state >> 32) % limit

    # Lodge ID, checkout deadline, walk to the common stop, transfer target.
    lodgings = tuple(
        (i, 600 + 30 * draw(5), 3 + draw(18), 65 + 15 * draw(3))
        for i in range((n + 119) // 120)
    )
    parties = []
    for _ in range(n):
        lodge, deadline, walk, _target = lodgings[draw(len(lodgings))]
        checkout = deadline - 5 * (draw(13) + draw(7))
        people = (1, 1, 2, 2, 2, 3, 4)[draw(7)]
        parties.append((lodge, checkout, checkout + walk, people))

    # Spread physical coaches over 48 five-minute departures from 9 am.
    # Route class distinguishes express and local service at peak and off peak.
    scheduled = (38, 53, 46, 64)
    coaches = (n + 23) // 24
    runs = []
    for i in range(coaches):
        departure = 540 + 5 * (((i + 1) * 48 - 1) // coaches)
        route = (2 if departure < 660 else 0) + (1 if draw(3) == 0 else 0)
        wave = 30 * (departure // 30)
        runs.append((wave, departure - 5, departure + scheduled[route], route))

    # Each active route class has equal historical coverage. Preserve repeated
    # observations and the relationship between planned and actual ride time.
    history = []
    active = {row[3] for row in runs}
    for route, duration in enumerate(scheduled):
        if route in active:
            for _ in range((n + 31) // 32):
                planned = duration + draw(5) - 2
                delay = draw(18 if route >= 2 else 11) - draw(7)
                history.append((route, planned, planned + delay, 2 + draw(5)))

    tables = (tuple(runs), tuple(parties), lodgings, tuple(history))
    edges = ((0, 1, ">=", 2), (1, 0, "==", 0), (0, 3, "==", 0))
    delay = ("-", ("col", 3, 2), ("col", 3, 1))
    terminal = ("+", ("+", ("col", 0, 2), delay), ("col", 3, 3))
    target = ("+", ("col", 1, 1), ("col", 2, 3))
    return tables, edges, 0, ("*", ("col", 1, 3), ("-", terminal, target))
