"""One-pass dispatch for the fixed archive jobs."""


def _circulation(state, schedule, ticks):
    if not ticks:
        return state
    period = len(schedule)
    if period == 1:
        last = schedule[0][-2][-1]
        issued = ticks * last
    else:
        # Each slot occurs once per whole period and possibly once more.
        numerator = ticks + period - 1
        issued = 0
        for matrix in schedule:
            issued += (numerator // period) * matrix[-2][-1]
            numerator -= 1
        last = schedule[(ticks - 1) % period][-2][-1]

    # Due boxes are the last one to three issues, with any unexpired
    # initial buckets supplying the missing entries on a short run.
    delay = len(state) - 2
    delta = state[-2] - last
    free = state[0] + delta
    used = state[-1] + delay * (issued + delta)
    if delay == 1:
        return free, last, used
    prev = schedule[(ticks - 2) % period][-2][-1] if ticks >= 2 else state[-2]
    delta = state[-3] - prev
    free += delta
    used += (delay - 1) * delta
    if delay == 2:
        return free, prev, last, used
    first = schedule[(ticks - 3) % period][-2][-1] if ticks >= 3 else state[ticks + 1]
    delta = state[1] - first
    return free + delta, first, prev, last, used + delta


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            rates = [(0, 0, 0)] * 6
            for key, access, folder, box in data["racks"]:
                a, f, b = rates[key]
                rates[key] = a + access, f + folder, b + box
            value = 0
            for key, times, folders, boxes in data["pulls"]:
                a, f, b = rates[key]
                value += times * (a + folders * f + boxes * b)
        elif kind == "ranges":
            n = data["n"]
            value = n * (n + 1) * (3 * data["setup"] + (n - 1) * data["stride"]
                                   + (n + 2) * data["scan"]) // 6
        elif kind == "step":
            value = _circulation(*data)
        elif kind == "walk":
            nxt, costs, queries = data
            paths = []
            for label, left in queries:
                elapsed = 0
                while left and (charge := costs[label]):
                    elapsed += charge
                    label = nxt[label]
                    left -= 1
                paths.append((label, elapsed))
            value = tuple(paths)
        else:
            raise ValueError("Unknown archive job")
        answers.append(value)
    return tuple(answers)
