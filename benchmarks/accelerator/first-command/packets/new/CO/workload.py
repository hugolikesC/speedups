"""Small planning jobs for a cooperative of flower market stalls."""

_REBATES = (
    "sum((lot[0] - tier[0] + 1) * (lot[1] * tier[1] + lot[2] * tier[2] + lot[3] * tier[3]) "
    "for lot in orders for tier in rebates if tier[0] <= lot[0])"
)
_SAMPLERS = (
    "sum(wrap + stems * (3 * base + gap * (high + mid + low)) "
    "for high in range(n) for mid in range(high) for low in range(mid))"
)


def _orders(draw):
    orders = tuple(
        (1 + draw(40), 1 + draw(5), 1 + draw(4), draw(4))
        for _ in range(1 + draw(18))
    )
    first = 1 + draw(4)
    rebates = []
    for _ in range(1 + draw(7)):
        rebates.append((first, 1 + draw(3), 1 + draw(4), 1 + draw(6)))
        first += 2 + draw(4)
    return "sum", _REBATES, {"orders": orders, "rebates": tuple(rebates)}


def _display(draw):
    return "ranges", _SAMPLERS, {
        "n": draw(19),
        "wrap": 12 + draw(64),
        "stems": 1 + draw(5),
        "base": 20 + draw(55),
        "gap": 2 + draw(9),
    }


def _rental(draw):
    state = (50 + draw(50), draw(16), draw(16), draw(16), draw(4001) - 1000)
    schedule = []
    for _ in range(1 + draw(4)):
        sent = 3 + draw(14)
        rent = 8 + draw(30)
        cleaning = 2 + draw(6)
        delivery = 25 + draw(76)
        schedule.append((
            (1, 0, 0, 1, 0, -sent),
            (0, 0, 0, 0, 0, sent),
            (0, 1, 0, 0, 0, 0),
            (0, 0, 1, 0, 0, 0),
            (0, rent, 0, -cleaning, 1, -delivery),
        ))
    return "step", "", (state, tuple(schedule), draw(121))


def _routes(draw):
    nxt, cost = [], []
    for _ in range(1 + draw(3)):
        first = len(nxt)
        width = 2 + draw(4)
        near = list(range(first, first + width))
        far = list(range(first + width, first + 2 * width))
        circuit = near + far[::-1]
        nxt.extend([0] * len(circuit))
        for stop, following in zip(circuit, circuit[1:] + circuit[:1]):
            nxt[stop] = following
        cost.extend(draw(9) - draw(9) for _ in circuit)
        for _ in range(draw(4)):
            nxt.append(first + draw(2 * width))
            cost.append(1 + draw(6))
    queries = tuple((draw(len(nxt)), draw(201)) for _ in range(1 + draw(16)))
    return "walk", "", (tuple(nxt), tuple(cost), queries)


def generate(seed, count):
    """Shuffle each group of four independently using local integer arithmetic."""
    state = ((seed & 0xffffffff) * 2654435761 + 17) & 0xffffffff

    def draw(stop):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * stop) >> 32

    jobs = []
    while len(jobs) < count:
        pending = [_orders, _display, _rental, _routes]
        while pending and len(jobs) < count:
            build = pending.pop(draw(len(pending)))
            jobs.append(build(draw))
    return tuple(jobs)


def direct(kind, source, data):
    """Calculate one answer in the supplied order."""
    if kind == "sum":
        orders, rebates = data["orders"], data["rebates"]
        return sum(
            (lot[0] - tier[0] + 1)
            * (lot[1] * tier[1] + lot[2] * tier[2] + lot[3] * tier[3])
            for lot in orders for tier in rebates if tier[0] <= lot[0]
        )
    if kind == "ranges":
        n, wrap, stems = data["n"], data["wrap"], data["stems"]
        base, gap = data["base"], data["gap"]
        return sum(
            wrap + stems * (3 * base + gap * (high + mid + low))
            for high in range(n) for mid in range(high) for low in range(mid)
        )
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            old = state + (1,)
            state = tuple(
                sum(a * b for a, b in zip(row, old))
                for row in schedule[tick % len(schedule)]
            )
        return state
    if kind == "walk":
        nxt, cost, queries = data
        answers = []
        for start, ticks in queries:
            stop, total = start, 0
            for _ in range(ticks):
                total += cost[stop]
                stop = nxt[stop]
            answers.append((stop, total))
        return tuple(answers)
    raise ValueError(kind)
