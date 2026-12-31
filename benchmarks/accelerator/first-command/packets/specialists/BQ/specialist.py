"""One-shot calculations for the boat hire depot report bundle."""

from itertools import accumulate


def _receipts(data):
    tariffs = data["tariffs"]
    first = tariffs[0][0]
    total = 0
    for model, boats, hours, members in data["orders"]:
        _, fee, hourly, rebate = tariffs[model - first]
        total += boats * (fee + hourly * hours) - rebate * members
    return total


def _offers(data):
    n = data["n"]
    # Four times the mean price. Keep the denominator until the end.
    price = 4 * data["fee"] + 2 * (n + 1) * data["hourly"] + (n + 3) * data["coach"]
    return n * (n + 1) * (n + 2) * price // 24


def _fleet(state, schedule, ticks):
    if not ticks:
        return state
    d = len(state)
    period = len(schedule)
    # Only the newest d-1 batches remain out. Read them newest first.
    out = [schedule[i % period][1][-1]
           for i in range(ticks - 1, max(-1, ticks - d), -1)]
    if ticks < d - 1:
        out.extend(state[1:d - ticks])
    return (sum(state) - sum(out), *out)


def _shuttle(nxt, cost, queries):
    # Circuit docks are numbered in traversal order starting at zero.
    size = nxt.index(0) + 1
    prefix = list(accumulate(cost[:size], initial=0))
    lap = prefix[-1]
    result = []
    for dock, steps in queries:
        minutes = 0
        while dock >= size and steps:
            minutes += cost[dock]
            dock = nxt[dock]
            steps -= 1
        if steps:
            wraps, end = divmod(dock + steps, size)
            minutes += wraps * lap + prefix[end] - prefix[dock]
            dock = end
        result.append((dock, minutes))
    return tuple(result)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            value = _receipts(data)
        elif kind == "ranges":
            value = _offers(data)
        elif kind == "step":
            value = _fleet(*data)
        elif kind == "walk":
            value = _shuttle(*data)
        else:
            raise ValueError("Unknown depot report")
        answers.append(value)
    return tuple(answers)
