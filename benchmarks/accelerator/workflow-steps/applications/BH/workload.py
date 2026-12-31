"""Dispatch forecasts for mixed vehicle tours with optional yard transfers."""


def generate(seed, n, m, horizon):
    """Return the timetable, seconds per stage and requested stage counts."""
    state = 1 + (10007 * seed + 1729) % 2147483646

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    nxt = []
    cost = []
    tours = []
    while len(nxt) < n:
        depot = len(nxt)
        fleet = draw(10)
        # Distances are in 100 m blocks. Speeds are 15, 30 and 45 km/h.
        if fleet < 3:  # Cargo bike
            calls = 6 + draw(13)
            seconds_per_block, nearest, spread, handling = 24, 2, 17, 50
        elif fleet < 8:  # Delivery van
            calls = 10 + draw(25)
            seconds_per_block, nearest, spread, handling = 12, 5, 51, 135
        else:  # Rigid truck
            calls = 2 + draw(8)
            seconds_per_block, nearest, spread, handling = 8, 30, 271, 540

        # A circuit includes one loading stage. Absorb a lone spare state.
        remaining = n - depot
        circuit = min(remaining, calls + 1)
        if remaining - circuit == 1:
            circuit += 1
        for stop in range(circuit):
            service = handling + draw(handling)
            if stop == 0:
                service += 3 * handling + 12 * (circuit - 1)
            travel = (nearest + draw(spread)) * seconds_per_block
            nxt.append(depot + stop + 1)
            cost.append(service + travel)
        nxt[-1] = depot

        # Some tours also take vehicles from satellite parking yards. Each
        # yard has a one-way transfer to a shared inspection before loading.
        spare = n - len(nxt)
        yards = 0
        if spare >= 2 and draw(5) < 3:
            yards = min(spare - 1, 1 + draw(3))
            if spare - yards == 2:
                yards += 1
            inspection = len(nxt)
            nxt.append(depot)
            cost.append(90 + draw(151))
            for _ in range(yards):
                nxt.append(inspection)
                cost.append(120 + (nearest + draw(spread)) * seconds_per_block)
        tours.append((depot, circuit, yards))

    # Dispatchers issue small batches of forecasts for one tour at a time.
    # The draw count stays fixed when just the forecast horizon changes.
    low = horizon // 2
    left = 0
    queries = []
    for i in range(m):
        if left == 0:
            depot, circuit, yards = tours[draw(len(tours))]
            left = 2 + draw(6)
        left -= 1
        request = draw(10)
        if request < 3:
            start = depot
        elif request < 5 and yards:
            start = depot + circuit + 1 + draw(yards)
        else:
            start = depot + draw(circuit)
        steps = horizon if i == 0 else low + draw(horizon - low + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Return the next stage and elapsed seconds for every dispatch request."""
    answers = []
    for state, steps in queries:
        seconds = 0
        for _ in range(steps):
            seconds += cost[state]
            state = nxt[state]
        answers.append((state, seconds))
    return tuple(answers)
