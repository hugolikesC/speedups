"""One batch of town bus dispatch calculations."""

from itertools import accumulate


def _walk(nxt, cost, queries):
    loop = nxt.index(0) + 1
    size = len(nxt)
    if len(queries) == 1:
        start, ticks = queries[0]
        end = start + ticks
        paid = 0
        if start >= loop:
            if end < size:
                return ((end, sum(cost[start:end])),)
            paid = sum(cost[start:])
            start = nxt[-1]
            end += start - size
        laps, stop = divmod(end, loop)
        if laps:
            paid += laps * sum(cost[:loop])
        paid += sum(cost[start:stop]) if start <= stop else -sum(cost[stop:start])
        return ((stop, paid),)

    prefix = list(accumulate(cost, initial=0))
    lap = prefix[loop]
    entry = nxt[-1]
    approach = prefix[size] - prefix[entry]
    answers = []
    for start, ticks in queries:
        end = start + ticks
        paid = -prefix[start]
        if start >= loop:
            if end < size:
                answers.append((end, paid + prefix[end]))
                continue
            paid += approach
            end += entry - size
        laps, stop = divmod(end, loop)
        answers.append((stop, paid + laps * lap + prefix[stop]))
    return tuple(answers)


def _step(state, schedule, ticks):
    if not ticks:
        return state
    if ticks == 1:
        return (*state[1:-1], state[0] + schedule[0][-2][-1], state[-1] + state[0])

    fleet = len(state) - 1
    phases = len(schedule)
    # A whole block restores both the queue order and the schedule phase.
    if fleet % phases == 0:
        block = fleet
    elif phases % fleet == 0:
        block = phases
    else:
        block = fleet * phases
    if ticks < 2 * block:
        line = list(state)
        total = line.pop()
        for t in range(ticks):
            old = line.pop(0)
            total += old
            line.append(old + schedule[t % phases][-2][-1])
        return (*line, total)

    turns, tail = divmod(ticks, fleet)
    front = state[:tail]
    line = list(state[tail:-1] + front)
    total = state[-1] + turns * sum(line) + sum(front)
    copies, extra = divmod(ticks, block)
    stride = block // fleet
    # Count backwards. A return h steps ago affects h // fleet later
    # tallies. Each earlier copy adds another stride such tallies.
    for h in range(block):
        count = copies + (h < extra)
        change = count * schedule[(ticks - 1 - h) % phases][-2][-1]
        line[-1 - h % fleet] += change
        total += change * (2 * (h // fleet) + (count - 1) * stride) // 2
    return (*line, total)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "step":
            answers.append(_step(*data))
        elif kind == "walk":
            answers.append(_walk(*data))
        elif kind == "ranges":
            n = data["n"]
            cost = (n + 1) * data["leg"] + (n - 2) * data["dwell"]
            answers.append(n * (n - 1) * cost // 6)
        else:
            rates = data["rates"]
            total = 0
            for code, trips, km, minutes in data["duties"]:
                _, base, distance, time = rates[code - 1]
                total += trips * (base + km * distance + minutes * time)
            answers.append(total)
    return tuple(answers)
