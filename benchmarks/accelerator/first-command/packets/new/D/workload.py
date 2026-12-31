"""Small planning calculations for a passenger ferry terminal."""


_WAIT = (
    "sum((party[1] + party[2]) * (party[3] - trip[1] + trip[2] - trip[3]) "
    "for party in bookings for trip in sailings if trip[0] == party[0])"
)
_RIDES = (
    "sum((first + origin) * (minutes + change * leg) "
    "for leg in range(n) for origin in range(leg + 1))"
)


def _waiting(pick):
    # Sailing number, gate opening lead, delay and walk from check-in.
    sailings = tuple((101 + 3 * i, 7 + pick(10), pick(21), 1 + pick(6))
                     for i in range(1 + pick(12)))
    # Sailing number, adults, children and check-in lead.
    bookings = tuple((sailings[pick(len(sailings))][0],
                      1 + pick(5), pick(4), 24 + pick(51))
                     for _ in range(1 + pick(18)))
    return "sum", _WAIT, {"bookings": bookings, "sailings": sailings}


def _rides(pick):
    # One more rider joins at each successive origin. All ride to the end.
    n = pick(19)
    change = pick(3) - 1
    minutes = 4 + pick(10) + (n if change < 0 else 0)
    return "ranges", _RIDES, {"n": n, "first": 2 + pick(25),
                              "minutes": minutes, "change": change}


def _boarding(pick):
    # At each minute boundary everyone advances one station. The final
    # counters track completed boardings and minutes spent in the line.
    stations = 1 + pick(3)
    state = tuple(pick(10) for _ in range(stations)) + (0, 0)
    d = len(state)
    moves = []
    for i in range(1, stations):
        moves.append((0,) * (i - 1) + (1,) + (0,) * (d - i + 1))
    moves.append((0,) * (stations - 1) + (1, 1, 0, 0))
    moves.append((1,) * stations + (0, 1, 0))
    tail = tuple(moves)
    schedule = []
    for _ in range(1 + pick(4)):
        intake = (0,) * d + (pick(10),)
        schedule.append((intake,) + tail)
    return "step", "", (state, tuple(schedule), pick(121))


def _connections(pick):
    # The main service is a loop. Each feeder stop links to an existing
    # stop, so transfer paths can merge before reaching the ferry.
    n = 2 + pick(39)
    loop = 2 + pick(min(n - 1, 10))
    nxt = tuple((i + 1) % loop if i < loop else pick(i) for i in range(n))
    cost = tuple(6 + pick(17) if i < loop else 1 + pick(8) for i in range(n))
    queries = tuple((pick(n), pick(201)) for _ in range(1 + pick(16)))
    return "walk", "", (nxt, cost, queries)


def generate(seed, count):
    """Shuffle each complete set of four tasks using local integer draws."""
    state = seed & ((1 << 64) - 1)

    def pick(bound):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return (state * bound) >> 64

    jobs = []
    while len(jobs) < count:
        group = [_waiting, _rides, _boarding, _connections]
        for i in (3, 2, 1):
            j = pick(i + 1)
            group[i], group[j] = group[j], group[i]
        for make_job in group:
            jobs.append(make_job(pick))
            if len(jobs) == count:
                break
    return tuple(jobs)


def direct(kind, source, data):
    if kind == "sum":
        bookings = data["bookings"]
        sailings = data["sailings"]
        return sum((party[1] + party[2]) * (party[3] - trip[1] + trip[2] - trip[3])
                   for party in bookings for trip in sailings if trip[0] == party[0])
    if kind == "ranges":
        n = data["n"]
        first = data["first"]
        minutes = data["minutes"]
        change = data["change"]
        return sum((first + origin) * (minutes + change * leg)
                   for leg in range(n) for origin in range(leg + 1))
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            matrix = schedule[tick % len(schedule)]
            updated = []
            for row in matrix:
                value = row[-1]
                for i, prior in enumerate(state):
                    value += row[i] * prior
                updated.append(value)
            state = tuple(updated)
        return state
    if kind == "walk":
        nxt, cost, queries = data
        results = []
        for start, ticks in queries:
            stop = start
            elapsed = 0
            for _ in range(ticks):
                elapsed += cost[stop]
                stop = nxt[stop]
            results.append((stop, elapsed))
        return tuple(results)
    raise ValueError("unknown job kind")
