"""Exact batch totals for the museum staffing schema."""


def _rotate(state, schedule, ticks):
    if not ticks:
        return state
    width = len(state) - 1
    teams = state[:-1] * 2
    pos = gain = elapsed = 0
    while ticks:
        for matrix in schedule:
            row = matrix[-1]
            gain += row[-1] + teams[pos] * row[0] + teams[pos + 1] * row[1]
            if width == 2:
                pos ^= 1
            else:
                gain += teams[pos + 2] * row[2]
                if width == 4:
                    gain += teams[pos + 3] * row[3]
                pos = (pos + matrix[0].index(1)) % width
            ticks -= 1
            if not ticks:
                break
        else:
            elapsed += len(schedule)
            if not pos:
                # Both the assignment and the next phase are back at the start.
                copies, ticks = divmod(ticks, elapsed)
                gain += copies * gain
    return teams[pos:pos + width] + (state[-1] + gain,)


def _walk(nxt, cost, queries):
    if len(queries) == 1:
        node, left = queries[0]
        if not left:
            return ((node, 0),)
        total = cost[node]
        entry = node = nxt[node]
        left -= 1
        lap = steps = 0
        while left:
            lap += cost[node]
            node = nxt[node]
            steps += 1
            left -= 1
            if node == entry:
                extra, left = divmod(left, steps)
                total += extra * lap
        return ((node, total + lap),)

    # Every station's first departure lands on the gallery cycle.
    node = nxt[0]
    index = [-1] * len(nxt)
    path = []
    before = []
    minutes = 0
    while index[node] < 0:
        index[node] = len(path)
        path.append(node)
        before.append(minutes)
        minutes += cost[node]
        node = nxt[node]

    length = len(path)
    answers = []
    for node, ticks in queries:
        if ticks:
            i = index[nxt[node]]
            laps, j = divmod(i + ticks - 1, length)
            answers.append((path[j], cost[node] + laps * minutes + before[j] - before[i]))
        else:
            answers.append((node, 0))
    return tuple(answers)


def solve(jobs):
    out = []
    for kind, _, data in jobs:
        if kind == "ranges":
            n = data["n"]
            count = n * (n + 1) // 2
            gaps = count * (n - 1) // 3
            out.append(count * (data["prep"] + data["briefing"]) +
                       gaps * (data["briefing"] + data["transfer"]))
        elif kind == "sum":
            # Six possible programs, with staff counts and extra minutes.
            totals = [0] * 12
            for code, people, prep, handover in data["roles"]:
                totals[code] += people
                totals[code + 6] += people * (prep + handover)
            value = 0
            for code, repeats, demo, reset in data["shows"]:
                value += repeats * ((demo + reset) * totals[code] + totals[code + 6])
            out.append(value)
        elif kind == "step":
            out.append(_rotate(*data))
        elif kind == "walk":
            out.append(_walk(*data))
        else:
            raise ValueError(kind)
    return tuple(out)
