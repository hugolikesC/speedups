"""Dispatch board calculations for synthetic town bus service plans."""


SUM_SOURCE = "sum(duty[1] * (rate[1] + duty[2] * rate[2] + duty[3] * rate[3]) for duty in duties for rate in rates if rate[0] == duty[0])"
RANGES_SOURCE = "sum((i - j) * leg + (i - j - 1) * dwell for i in range(n) for j in range(i))"


def _board(draw):
    stops = 2 + draw(17)
    leg = 90 + draw(211)
    dwell = 12 + draw(34)
    turn = 120 + draw(181)
    fleet = 1 + draw(4)
    ride = (stops - 1) * leg + (stops - 2) * dwell
    circuit = 2 * (ride + turn)
    departures = min(120, (8 + draw(9)) * 3600 * fleet // circuit)
    journey = {"n": stops, "leg": leg, "dwell": dwell}

    # A duty lists tariff, number of circuits, kilometres per circuit,
    # and billable minutes per circuit. The first is the featured route.
    rates = tuple((i, 500 + draw(2001), 45 + draw(96), 38 + draw(43))
                  for i in range(1, 2 + draw(7)))
    duties = [(1 + draw(len(rates)), departures, 1 + (stops - 1) * leg // 75,
               (circuit + 59) // 60)]
    for _ in range(draw(18)):
        km = 3 + draw(43)
        duties.append((1 + draw(len(rates)), 2 + draw(34), km, 3 * km + 4 + draw(16)))
    budget = {"duties": tuple(duties), "rates": rates}

    # Stops have distinct outbound and inbound calls. A depot approach
    # joins one terminal. Each departure changes the deviation in seconds.
    loop = 2 * (stops - 1)
    size = loop + draw(7)
    terminal = draw(2) * (stops - 1)
    nxt = tuple(range(1, loop)) + (0,) + tuple(
        i + 1 if i + 1 < size else terminal for i in range(loop, size))
    cost = tuple(draw(29) - 11 - (turn // 5 if i in (0, stops - 1) else 0)
                 for i in range(size))
    queries = []
    for _ in range(1 + draw(16)):
        start = draw(size) if draw(3) else terminal
        queries.append((start, draw(201)))
    routes = (nxt, cost, tuple(queries))

    # Dispatch the head bus, rotate it to the back with the expected
    # circuit drift and accumulate its old deviation in the last field.
    state = tuple(draw(271) - 90 for _ in range(fleet)) + (0,)
    shifts = tuple((0,) * (i + 1) + (1,) + (0,) * (fleet - i)
                   for i in range(fleet - 1))
    tally = (1,) + (0,) * (fleet - 1) + (1, 0)
    drift = sum(cost[:loop])
    schedule = []
    for _ in range(1 + draw(4)):
        returning = (1,) + (0,) * fleet + (drift + draw(91) - 45,)
        schedule.append(shifts + (returning, tally))
    rotation = (state, tuple(schedule), draw(departures + 1))

    return [("sum", SUM_SOURCE, budget), ("ranges", RANGES_SOURCE, journey),
            ("walk", "", routes), ("step", "", rotation)]


def generate(seed, count):
    if type(count) is not int or not 0 <= count <= 128:
        raise ValueError("invalid job count")
    state = (seed + 8191) % (1 << 64)

    def draw(bound):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) % (1 << 64)
        return (state * bound) >> 64

    jobs = []
    for _ in range(0, count, 4):
        batch = _board(draw)
        for i in (3, 2, 1):
            j = draw(i + 1)
            batch[i], batch[j] = batch[j], batch[i]
        jobs.extend(batch)
    return tuple(jobs[:count])


def direct(kind, source, data):
    if kind == "sum":
        duties = data["duties"]
        rates = data["rates"]
        return sum(duty[1] * (rate[1] + duty[2] * rate[2] + duty[3] * rate[3])
                   for duty in duties for rate in rates if rate[0] == duty[0])
    if kind == "ranges":
        n = data["n"]
        leg = data["leg"]
        dwell = data["dwell"]
        return sum((i - j) * leg + (i - j - 1) * dwell
                   for i in range(n) for j in range(i))
    if kind == "step":
        state, schedule, ticks = data
        for t in range(ticks):
            matrix = schedule[t % len(schedule)]
            state = tuple(row[-1] + sum(a * b for a, b in zip(row, state))
                          for row in matrix)
        return state
    if kind == "walk":
        nxt, cost, queries = data
        answers = []
        for start, ticks in queries:
            stop = start
            total = 0
            for _ in range(ticks):
                total += cost[stop]
                stop = nxt[stop]
            answers.append((stop, total))
        return tuple(answers)
    raise ValueError("unknown job kind")
