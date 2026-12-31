"""Single-batch solver for the fixed warehouse planning schemas."""

from itertools import accumulate


def _transfers(data):
    # Each route appears in the leg table and IDs start at zero.
    legs = data["legs"]
    travel = [0] * len(legs)
    full = travel.copy()
    empty = travel.copy()
    for route, base, per_full, per_empty in legs:
        travel[route] += base
        full[route] += per_full
        empty[route] += per_empty
    seconds = 0
    for route, trips, loaded, bare in data["loads"]:
        seconds += trips * (travel[route] + full[route] * loaded + empty[route] * bare)
    return seconds


def _patrol(data):
    state, schedule, ticks = data
    x, y, u, v, distance = state
    period = len(schedule)
    if ticks >= 2 * period:
        # A nonzero net turn is a half turn if the number of right-angle
        # changes is even. Otherwise it is a quarter turn in either direction.
        span = quarter_turns = 0
        for step in schedule:
            span += step[0][2]
            if step[2][2] == 0:
                quarter_turns += 1
        passes = 4 if quarter_turns % 2 else 2
        groups, ticks = divmod(ticks, passes * period)
        distance += groups * passes * span
    for i in range(ticks):
        step = schedule[i % period]
        length = step[0][2]
        x += u * length
        y += v * length
        distance += length
        c = step[2][2]
        if c:
            if c < 0:
                u, v = -u, -v
        elif step[3][2] > 0:
            u, v = -v, u
        else:
            u, v = v, -u
    return x, y, u, v, distance


def _conveyor(data):
    nxt, cost, queries = data
    size = nxt.index(0) + 1
    prefix = tuple(accumulate(cost[:size], initial=0))
    lap = prefix[-1]
    answers = []
    for pos, steps in queries:
        seconds = 0
        while pos >= size and steps:
            seconds += cost[pos]
            pos = nxt[pos]
            steps -= 1
        if steps:
            laps, end = divmod(pos + steps, size)
            seconds += laps * lap + prefix[end] - prefix[pos]
            pos = end
        answers.append((pos, seconds))
    return tuple(answers)


def solve(jobs):
    """Return every answer in input order. Sources only label the fixed formulas."""
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            value = _transfers(data)
        elif kind == "ranges":
            n = data["n"]
            # One fixed charge per triple and C(n+1, 4) of each gap.
            weight = 4 * data["handle"] + (n + 1) * (data["empty"] + data["loaded"])
            value = n * (n - 1) * (n - 2) * weight // 24
        elif kind == "step":
            value = _patrol(data)
        else:
            value = _conveyor(data)
        answers.append(value)
    return tuple(answers)
