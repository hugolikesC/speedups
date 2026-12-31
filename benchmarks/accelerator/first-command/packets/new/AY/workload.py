"""Independent planning requests for a municipal park furniture workshop."""


def _parts(draw):
    models = draw(1, 6)
    orders = tuple(
        (draw(1, models), draw(0, 6), draw(1, 9), draw(0, 3))
        for _ in range(draw(1, 18))
    )
    supplies = []
    for model in range(1, models + 1):
        for _ in range(draw(1, 3)):
            complete = draw(2, 12)
            supplies.append((model, complete, draw(0, complete), draw(25, 3200)))
    source = (
        "sum((job[1]*part[1] + job[2]*part[2] + job[3])*part[3] "
        "for job in orders for part in supplies if part[0] == job[0])"
    )
    return "sum", source, {"orders": orders, "supplies": tuple(supplies)}


def _inspection(draw):
    source = (
        "sum((initial + cohort)*(minutes + (week - cohort)*wear) "
        "for week in range(n) for cohort in range(week + 1))"
    )
    params = {"n": draw(0, 18), "initial": draw(2, 14),
              "minutes": draw(4, 15), "wear": draw(1, 4)}
    return "ranges", source, params


def _slats(draw):
    stages = draw(1, 3)
    state = (draw(50, 125),) + tuple(draw(1, 12) for _ in range(stages)) + (0,)
    d = len(state)
    schedule = []
    for _ in range(draw(1, 4)):
        swaps = draw(1, 12)
        rate, fee = draw(180, 650), draw(100, 850)
        # Completed boards return before new exchanges. Each intermediate
        # stage gets the preceding stage's old count, all on the same day.
        rows = [(1,) + (0,) * (stages - 1) + (1, 0, -swaps),
                (0,) * d + (swaps,)]
        for old in range(1, stages):
            rows.append((0,) * old + (1,) + (0,) * (d - old))
        rows.append((0,) * stages + (rate, 1, fee))
        schedule.append(tuple(rows))
    return "step", "", (state, tuple(schedule), draw(0, 120))


def _shuffle(values, draw):
    for j in range(len(values) - 1, 0, -1):
        i = draw(0, j)
        values[i], values[j] = values[j], values[i]


def _route(draw):
    size = draw(2, 40)
    route = list(range(size))
    _shuffle(route, draw)
    prep = draw(0, min(4, size - 2))
    nxt = [0] * size
    costs = [0] * size
    for index, stop in enumerate(route):
        nxt[stop] = route[index + 1] if index + 1 < size else route[prep]
        costs[stop] = draw(2, 8) if index < prep else draw(5, 24)
    queries = []
    for _ in range(draw(1, 16)):
        start = route[0] if draw(0, 3) == 0 else draw(0, size - 1)
        queries.append((start, draw(0, 200)))
    return "walk", "", (tuple(nxt), tuple(costs), tuple(queries))


def generate(seed, count):
    if not 0 <= count <= 128:
        raise ValueError("invalid job count")
    # One private integer sequence per request, independent of Python's RNG.
    mask = (1 << 64) - 1
    state = (2 * seed if seed >= 0 else -2 * seed - 1) & mask

    def draw(low, high):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return low + ((state * (high - low + 1)) >> 64)

    jobs = []
    while len(jobs) < count:
        packet = [_parts, _inspection, _slats, _route]
        _shuffle(packet, draw)
        for build in packet:
            jobs.append(build(draw))
            if len(jobs) == count:
                break
    return tuple(jobs)


def direct(kind, source, data):
    if kind == "sum":
        orders, supplies = data["orders"], data["supplies"]
        return sum((job[1]*part[1] + job[2]*part[2] + job[3])*part[3]
                   for job in orders for part in supplies if part[0] == job[0])
    if kind == "ranges":
        n, initial = data["n"], data["initial"]
        minutes, wear = data["minutes"], data["wear"]
        return sum((initial + cohort)*(minutes + (week - cohort)*wear)
                   for week in range(n) for cohort in range(week + 1))
    if kind == "step":
        state, schedule, ticks = data
        for t in range(ticks):
            old = state + (1,)
            state = tuple(sum(a * b for a, b in zip(row, old))
                          for row in schedule[t % len(schedule)])
        return state
    if kind == "walk":
        nxt, costs, queries = data
        results = []
        for state, ticks in queries:
            total = 0
            for _ in range(ticks):
                total += costs[state]
                state = nxt[state]
            results.append((state, total))
        return tuple(results)
    raise ValueError("unknown job kind")
