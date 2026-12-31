"""Material and service estimates for an outdoor festival layout."""

from itertools import cycle, islice


PLOTS = (
    "sum(plot[1]*plot[2]*rate[1] + plot[3]*rate[2] + rate[3] "
    "for plot in plots for rate in quotes if rate[0] == plot[0])"
)
LEADS = "sum(lead + i*depth + j*frontage for i in range(n) for j in range(i+1))"


def _move(direction, rise, growth):
    # Traverse a full line, step to the next row, or do both in order.
    return (
        (1, 0, direction, 0, 0),
        (0, 1, 0, 0, rise),
        (0, 0, 1, 0, growth),
        (0, 0, abs(direction), 1, rise),
    )


def generate(seed, count):
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(bound):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * bound) >> 64

    def shuffle(items):
        for j in range(len(items)-1, 0, -1):
            k = draw(j+1)
            items[j], items[k] = items[k], items[j]

    jobs = []
    while len(jobs) < count:
        # One planning round covers one festival area.
        width, length = 2 + draw(5), 3 + draw(7)
        frontage, depth = 10 * width + draw(8), 10 * length + draw(12)
        rows = draw(19)

        quotes = tuple((j, 85 + draw(270), 25 + draw(90), 300 + draw(900))
                       for j in range(1 + draw(6)))
        plots = []
        for _ in range(1 + draw(18)):
            a, b = width + draw(3), length + draw(4)
            edging = 2 * (a + b) - 1 - draw(a)
            plots.append((draw(len(quotes)), a, b, edging))
        surfacing = ("sum", PLOTS, {"plots": tuple(plots), "quotes": quotes})
        leads = ("ranges", LEADS, {"n": rows, "lead": 12 + draw(61),
                                   "depth": depth, "frontage": frontage})

        # Some crews record a separate tick for the turn between rows.
        direction = 1 if draw(2) else -1
        schedule = []
        for sign in (direction, -direction):
            if draw(2):
                schedule.append(_move(sign, 0, 0))
                schedule.append(_move(0, depth, frontage))
            else:
                schedule.append(_move(sign, depth, frontage))
        initial = (draw(1001)-500, draw(1001)-500, frontage, 0)
        ticks = draw(rows * len(schedule) // 2 + 1)
        rope = ("step", "", (initial, tuple(schedule), ticks))

        # Supply carts follow a perimeter loop. Service entrances can
        # merge before reaching it. The numbers are map identifiers.
        size = 2 + draw(39)
        order = list(range(size))
        shuffle(order)
        loop = 2 + draw(size-1)
        nxt = [0] * size
        costs = [0] * size
        for i, point in enumerate(order):
            if i < loop:
                nxt[point] = order[(i+1) % loop]
            else:
                nxt[point] = order[draw(i)]
            costs[point] = (depth + draw(140)) // 10 + 6 + draw(30)
        queries = tuple((order[draw(size)], draw(201)) for _ in range(1 + draw(16)))
        service = ("walk", "", (tuple(nxt), tuple(costs), queries))

        group = [surfacing, leads, rope, service]
        shuffle(group)
        jobs.extend(group)
    return tuple(jobs[:count])


def direct(kind, source, data):
    if kind == "sum":
        plots, quotes = data["plots"], data["quotes"]
        return sum(plot[1]*plot[2]*rate[1] + plot[3]*rate[2] + rate[3]
                   for plot in plots for rate in quotes if rate[0] == plot[0])
    if kind == "ranges":
        n, lead = data["n"], data["lead"]
        depth, frontage = data["depth"], data["frontage"]
        return sum(lead + i*depth + j*frontage for i in range(n) for j in range(i+1))
    if kind == "step":
        initial, schedule, ticks = data
        east, north, span, rope = initial
        for step in islice(cycle(schedule), ticks):
            east += step[0][2] * span
            north += step[1][4]
            rope += step[3][2] * span + step[3][4]
            span += step[2][4]
        return east, north, span, rope
    nxt, cost, queries = data
    answers = []
    for start, ticks in queries:
        seconds = 0
        for _ in range(ticks):
            seconds += cost[start]
            start = nxt[start]
        answers.append((start, seconds))
    return tuple(answers)
