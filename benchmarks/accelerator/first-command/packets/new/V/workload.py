"""Small routing calculations for warehouse planning waves."""


class _Draw:
    """A local 64-bit sequence with a fixed mapping into [0, stop)."""

    def __init__(self, seed):
        self.state = seed % (1 << 64)

    def __call__(self, stop):
        self.state = (6364136223846793005 * self.state + 1442695040888963407) % (1 << 64)
        return (self.state * stop) >> 64


def _transfer(draw):
    routes = 1 + draw(6)
    legs = tuple(
        (i if i < routes else draw(routes), 5 + draw(86), 3 + draw(7), 1 + draw(3))
        for i in range(routes + draw(19 - routes))
    )
    loads = tuple(
        (draw(routes), 1 + draw(8), 1 + draw(10), draw(7))
        for _ in range(1 + draw(18))
    )
    source = (
        "sum(load[1] * (leg[1] + leg[2] * load[2] + leg[3] * load[3]) "
        "for load in loads for leg in legs if leg[0] == load[0])"
    )
    return "sum", source, {"loads": loads, "legs": legs}


def _aisle(draw):
    empty = 1 + draw(6)
    data = {"n": draw(19), "empty": empty, "loaded": empty + 1 + draw(5),
            "handle": 5 + draw(86)}
    source = (
        "sum(handle + (j - i) * empty + (k - j) * loaded "
        "for k in range(n) for j in range(k) for i in range(j))"
    )
    return "ranges", source, data


def _patrol(draw):
    directions = ((1, 0), (0, 1), (-1, 0), (0, -1))
    u, v = directions[draw(4)]
    state = (draw(201) - 100, draw(201) - 100, u, v, draw(10001))
    turns = [draw(4) for _ in range(1 + draw(4))]
    # Nonzero net rotation closes the path within four schedule repetitions.
    if sum(turns) % 4 == 0:
        turns[-1] = (turns[-1] + 1) % 4
    schedule = []
    for turn in turns:
        length = 10 + draw(91)
        c, s = directions[turn]
        schedule.append((
            (1, 0, length, 0, 0, 0),
            (0, 1, 0, length, 0, 0),
            (0, 0, c, -s, 0, 0),
            (0, 0, s, c, 0, 0),
            (0, 0, 0, 0, 1, length),
        ))
    return "step", "", (state, tuple(schedule), draw(121))


def _conveyor(draw):
    n = 2 + draw(39)
    ring = 2 + draw(n - 1)
    nxt = tuple(range(1, ring)) + (0,) + tuple(draw(i) for i in range(ring, n))
    cost = tuple(1 + draw(45) for _ in range(n))
    queries = tuple((draw(n), draw(201)) for _ in range(1 + draw(16)))
    return "walk", "", (nxt, cost, queries)


def generate(seed, count):
    """Return a prefix of independently shuffled four-job planning waves."""
    draw = _Draw(seed)
    jobs = []
    for _ in range(0, count, 4):
        wave = [_transfer, _aisle, _patrol, _conveyor]
        for i in range(3, 0, -1):
            j = draw(i + 1)
            wave[i], wave[j] = wave[j], wave[i]
        for make in wave[:count - len(jobs)]:
            jobs.append(make(draw))
    return tuple(jobs)


def direct(kind, source, data):
    """Evaluate one job in the generated schema in its original order."""
    if kind == "sum":
        loads, legs = data["loads"], data["legs"]
        return sum(load[1] * (leg[1] + leg[2] * load[2] + leg[3] * load[3])
                   for load in loads for leg in legs if leg[0] == load[0])
    if kind == "ranges":
        n, empty, loaded, handle = data["n"], data["empty"], data["loaded"], data["handle"]
        return sum(handle + (j - i) * empty + (k - j) * loaded
                   for k in range(n) for j in range(k) for i in range(j))
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            matrix = schedule[tick % len(schedule)]
            state = tuple(row[-1] + sum(a * x for a, x in zip(row, state))
                          for row in matrix)
        return state
    if kind == "walk":
        nxt, cost, queries = data
        answers = []
        for start, ticks in queries:
            pos = start
            total = 0
            for _ in range(ticks):
                total += cost[pos]
                pos = nxt[pos]
            answers.append((pos, total))
        return tuple(answers)
    raise ValueError("Unknown job kind")
