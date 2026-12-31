"""Production checks for short runs of a wooden tile game."""

_PIECES = (
    "sum((order[1] * order[2] + order[3]) * (tray[1] + tray[2] + tray[3]) "
    "for order in orders for tray in trays if order[0] == tray[0])"
)
_PIPS = "sum((i + j) * copies for i in range(n) for j in range(i + 1))"


class _Draw:
    """Local Park-Miller sequence with inclusive integer bounds."""

    def __init__(self, seed):
        self.state = (seed % 2147483646 + 1) * 48271 % 2147483647

    def __call__(self, low, high):
        self.state = self.state * 48271 % 2147483647
        return low + (self.state - 1) * (high - low + 1) // 2147483646


def _transfer(d, intake):
    # Unstarted games, zero or more packing stations, finished games.
    rows = [[0] * (d + 1) for _ in range(d)]
    rows[0][0] = 1
    rows[0][-1] = -intake
    rows[1][-1] = intake
    for i in range(2, d):
        rows[i][i - 1] = 1
    rows[-1][d - 1] = 1
    return tuple(tuple(row) for row in rows)


def _line(draw, copies):
    d = draw(2, 5)
    peak = draw(1, min(40, copies // 40 + 1))
    queued = tuple(draw(0, min(peak, copies // 8)) for _ in range(d - 2))
    packed = draw(0, copies // 4)
    remaining = copies - packed - sum(queued)
    state = (remaining, *queued, packed)
    rates = (peak,) + tuple(draw(0, peak) for _ in range(draw(0, 3)))
    schedule = tuple(_transfer(d, rate) for rate in rates)
    # Even a shift running at peak throughout cannot exhaust the backlog early.
    return state, schedule, draw(0, min(120, remaining // peak))


def _labels(draw, copies):
    # A short leader feeds into the repeating pitches of the label drum.
    marks = draw(2, 40)
    leader = draw(0, min(4, marks - 2))
    nxt = tuple(range(1, marks)) + (leader,)
    cost = tuple(draw(-180, 180) if i < leader else draw(-35, 35)
                 for i in range(marks))
    queries = tuple((draw(0, marks - 1), draw(0, min(200, copies)))
                    for _ in range(draw(1, 16)))
    return nxt, cost, queries


def _lot(draw):
    editions = draw(1, 6)
    capacities = (4, 6, 8, 12)
    orders = tuple((draw(1, editions), draw(1, 36), capacities[draw(0, 3)], draw(0, 4))
                   for _ in range(draw(1, 18)))
    trays = tuple((edition, draw(0, 30), draw(1, 25), draw(0, 8))
                  for edition in range(1, editions + 1)
                  for _ in range(draw(1, 3)))
    copies = sum(cartons * capacity + samples for _, cartons, capacity, samples in orders)
    jobs = [
        ("sum", _PIECES, {"orders": orders, "trays": trays}),
        ("ranges", _PIPS, {"n": draw(4, 18), "copies": copies}),
        ("step", "", _line(draw, copies)),
        ("walk", "", _labels(draw, copies)),
    ]
    for i in range(3, 0, -1):
        j = draw(0, i)
        jobs[i], jobs[j] = jobs[j], jobs[i]
    return jobs


def generate(seed, count):
    """Each consecutive group of four jobs concerns one production lot."""
    if not 0 <= count <= 128:
        raise ValueError("count outside 0..128")
    draw = _Draw(seed)
    jobs = []
    while len(jobs) < count:
        jobs.extend(_lot(draw))
    return tuple(jobs[:count])


def direct(kind, source, data):
    """Run each requested calculation literally on the supplied records."""
    if kind == "sum":
        orders, trays = data["orders"], data["trays"]
        return sum((order[1] * order[2] + order[3]) * (tray[1] + tray[2] + tray[3])
                   for order in orders for tray in trays if order[0] == tray[0])
    if kind == "ranges":
        n, copies = data["n"], data["copies"]
        return sum((i + j) * copies for i in range(n) for j in range(i + 1))
    if kind == "step":
        state, schedule, ticks = data
        for tick in range(ticks):
            matrix = schedule[tick % len(schedule)]
            state = tuple(row[-1] + sum(row[i] * state[i] for i in range(len(state)))
                          for row in matrix)
        return state
    if kind == "walk":
        nxt, cost, queries = data
        results = []
        for pos, length in queries:
            total = 0
            for _ in range(length):
                total += cost[pos]
                pos = nxt[pos]
            results.append((pos, total))
        return tuple(results)
    raise ValueError("unknown operation")
