"""A mixed planning batch for collecting unclaimed parcels from lockers."""


INVOICE = "sum(stop[1]*rate[1] + stop[2]*rate[2] + stop[3]*rate[3] for stop in visits for rate in prices if rate[0] == stop[0])"
WINDOWS = "sum(callout + (arrival-expiry)*storage + (arrival-dispatch)*courier for arrival in range(n) for dispatch in range(arrival+1) for expiry in range(dispatch+1))"


def _ageing(draw, banks):
    # Each age group advances one day. Pickups are bounded by shares of
    # the smallest intake, so even the quietest cohort covers its quotas.
    ages = 1 + draw(4)
    minimum = banks * (12 + draw(13))
    caps = [minimum * pct // 100 for pct in (50, 24, 13, 7)[:ages]]
    state = tuple(minimum - sum(caps[:i]) + draw(minimum // 5 + 1)
                  for i in range(ages)) + (0,)
    schedule = []
    for _ in range(1 + draw(4)):
        intake = minimum + draw(minimum // 4 + 1)
        matrix = [(0,) * (ages + 1) + (intake,)]
        for i, cap in enumerate(caps):
            row = [0] * (ages + 2)
            row[i] = 1
            row[-1] = -(cap - draw(cap // 5 + 1))
            if i == ages - 1:
                row[ages] = 1  # Accumulate uncollected parcels leaving storage.
            matrix.append(tuple(row))
        schedule.append(tuple(matrix))
    return state, tuple(schedule), draw(121)


def _route(draw, visits):
    # The first pass includes some temporary clearances before the regular
    # round. Nearby banks in a zone are served together.
    size = len(visits)
    order = sorted(range(size), key=lambda j: visits[j][0])
    resume = draw(1 + size // 3)
    nxt = [0] * size
    for i in range(1, size):
        nxt[order[i - 1]] = order[i]
    nxt[order[-1]] = order[resume]
    seconds = tuple(75 * banks + 11 * regular + 24 * bulky + 60 * (1 + draw(9))
                    for _, banks, regular, bulky in visits)
    queries = tuple((draw(size), draw(201)) for _ in range(1 + draw(16)))
    return tuple(nxt), seconds, queries


def generate(seed, count):
    state = seed % (1 << 64)

    def draw(bound):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) % (1 << 64)
        return state * bound >> 64

    jobs = []
    while len(jobs) < count:
        size = 2 + draw(17)
        zones = 1 + draw(min(7, size))
        first_zone = 10 * (1 + len(jobs) // 4)
        prices = tuple((first_zone + i, 70 + draw(151), 8 + draw(12), 19 + draw(18))
                       for i in range(zones))
        stops = []
        for i in range(size):
            zone = i if i < zones else draw(zones)
            banks = 1 + draw(3)
            stops.append((first_zone + zone, banks, banks * (1 + draw(12)), draw(3 * banks + 1)))
        visits = tuple(stops)
        timing = dict(n=draw(19), storage=3 + draw(15), courier=800 + draw(901),
                      callout=prices[draw(zones)][1])
        district = [
            ("sum", INVOICE, {"visits": visits, "prices": prices}),
            ("ranges", WINDOWS, timing),
            ("step", "", _ageing(draw, sum(stop[1] for stop in visits))),
            ("walk", "", _route(draw, visits)),
        ]
        for i in range(3, 0, -1):
            j = draw(i + 1)
            district[i], district[j] = district[j], district[i]
        jobs.extend(district)
    return tuple(jobs[:count])


def direct(kind, source, data):
    if kind == "sum":
        visits = data["visits"]
        prices = data["prices"]
        return sum(stop[1]*rate[1] + stop[2]*rate[2] + stop[3]*rate[3]
                   for stop in visits for rate in prices if rate[0] == stop[0])
    if kind == "ranges":
        n = data["n"]
        storage = data["storage"]
        courier = data["courier"]
        callout = data["callout"]
        return sum(callout + (arrival-expiry)*storage + (arrival-dispatch)*courier
                   for arrival in range(n) for dispatch in range(arrival+1)
                   for expiry in range(dispatch+1))
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            update = schedule[tick % len(schedule)]
            state = tuple(row[-1] + sum(a * b for a, b in zip(row, state))
                          for row in update)
        return state
    nxt, cost, queries = data
    answers = []
    for start, ticks in queries:
        elapsed = 0
        for _ in range(ticks):
            elapsed += cost[start]
            start = nxt[start]
        answers.append((start, elapsed))
    return tuple(answers)
