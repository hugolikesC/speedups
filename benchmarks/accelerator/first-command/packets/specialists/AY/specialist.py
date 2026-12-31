"""Batch totals for the four park bench planning operations."""


def _parts(data):
    orders = data["orders"]
    supplies = data["supplies"]
    if len(orders) == 1:
        model, full, quick, extras = orders[0]
        total = 0
        for key, a, b, price in supplies:
            if key == model:
                total += (a * full + b * quick + extras) * price
        return total

    # One or more supply records exist for every consecutive model number.
    size = len(supplies) + 1
    rebuilds = [0] * size
    fixes = [0] * size
    spares = [0] * size
    for model, full, quick, extras in orders:
        rebuilds[model] += full
        fixes[model] += quick
        spares[model] += extras
    total = 0
    for model, a, b, price in supplies:
        total += (rebuilds[model] * a + fixes[model] * b + spares[model]) * price
    return total


def _inspection(data):
    # Cohort c and age d are nonnegative with c+d < n. The sums of 1,
    # c (or d), and c*d are respectively C(n+1,2), C(n+1,3), C(n+1,4).
    n, initial = data["n"], data["initial"]
    base = 4 * data["minutes"] * (3 * initial + n - 1)
    extra = data["wear"] * (n - 1) * (4 * initial + n - 2)
    return n * (n + 1) * (base + extra) // 24


def _slats(data):
    state, schedule, ticks = data
    if not ticks:
        return state
    stages = len(state) - 2
    period = len(schedule)
    ready, cents = state[0], state[-1]
    result = list(state)

    # Initial batches complete back to front. The final queue contains
    # recent exchanges and any initial batches still in the workshop.
    for j in range(1, stages + 1):
        if j <= ticks:
            bill = schedule[(j - 1) % period][-1]
            cents += state[stages + 1 - j] * bill[-3] + bill[-1]
            result[j] = schedule[(ticks - j) % period][1][-1]
        else:
            result[j] = state[j - ticks]
        ready += state[j] - result[j]

    # After the queue fills, an exchange in phase i is billed exactly
    # 'stages' days later. Count occurrences of each such phase.
    if ticks > stages:
        cycles, tail = divmod(ticks - stages, period)
        for i, day in enumerate(schedule):
            bill = schedule[(i + stages) % period][-1]
            cents += (cycles + (i < tail)) * (day[1][-1] * bill[-3] + bill[-1])
    result[0] = ready
    result[-1] = cents
    return tuple(result)


def _route(data):
    nxt, costs, queries = data
    size = len(nxt)
    # A single open approach has one stop with no incoming edge. In a
    # pure circuit any start works. The extra marker covers this case.
    rank = [0] * (size + 1)
    for stop in nxt:
        rank[stop] = 1
    point = rank.index(0)
    if point == size:
        point = 0

    order = [0] * size
    clock = [0] * size
    elapsed = 0
    for i in range(size):
        rank[point] = i
        order[i] = point
        clock[i] = elapsed
        elapsed += costs[point]
        point = nxt[point]
    entry = rank[point]
    length = size - entry
    lap = elapsed - clock[entry]

    answers = []
    for start, steps in queries:
        i = rank[start]
        j = i + steps
        minutes = -clock[i]
        if j >= size:
            turns, offset = divmod(j - entry, length)
            j = entry + offset
            minutes += turns * lap
        answers.append((order[j], minutes + clock[j]))
    return tuple(answers)


def solve(jobs):
    """Read the operation tags and return all answers in submission order."""
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            answers.append(_parts(data))
        elif kind == "ranges":
            answers.append(_inspection(data))
        elif kind == "step":
            answers.append(_slats(data))
        elif kind == "walk":
            answers.append(_route(data))
        else:
            raise ValueError("unknown operation")
    return tuple(answers)
