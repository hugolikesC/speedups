"""Compute the four museum staffing reports in their supplied order."""


def _rotation(state, schedule, ticks):
    if not ticks:
        return state
    posts = len(state) - 1
    phases = len(schedule)
    # The first destination row reveals the source of post zero.
    offsets = [matrix[0].index(1) for matrix in schedule]
    move = sum(offsets) % posts
    # For two to four posts a nonzero shift is a half-turn or coprime.
    repeats = 1 if move == 0 else 2 if 2 * move == posts else posts
    period = repeats * phases
    blocks, tail = divmod(ticks, period)

    teams = state[:-1] * 2
    pos = gain = 0
    final_pos = extra = 0
    for tick in range(period if blocks else tail):
        phase = tick % phases
        row = schedule[phase][-1]
        gain += row[-1] + row[0] * teams[pos] + row[1] * teams[pos + 1]
        if posts >= 3:
            gain += row[2] * teams[pos + 2]
        if posts == 4:
            gain += row[3] * teams[pos + 3]
        pos = (pos + offsets[phase]) % posts
        if tick + 1 == tail:
            final_pos, extra = pos, gain

    return teams[final_pos:final_pos + posts] + (state[-1] + blocks * gain + extra,)


def _relief(nxt, cost, queries):
    # Every successor lies on the same gallery circuit.
    first = nxt[0]
    node = first
    position = [0] * len(nxt)
    circuit = []
    prefix = [0]
    minutes = 0
    while True:
        position[node] = len(circuit)
        circuit.append(node)
        minutes += cost[node]
        prefix.append(minutes)
        node = nxt[node]
        if node == first:
            break

    length = len(circuit)
    result = []
    for start, ticks in queries:
        if not ticks:
            result.append((start, 0))
            continue
        # Pay for the first departure even if it was a briefing.
        begin = position[nxt[start]]
        laps, end = divmod(begin + ticks - 1, length)
        result.append((circuit[end], cost[start] + laps * minutes + prefix[end] - prefix[begin]))
    return tuple(result)


def solve(jobs):
    answers = []
    append = answers.append
    for kind, _, data in jobs:
        if kind == "sum":
            people = [0] * 6
            overhead = [0] * 6
            for program, staff, prep, handover in data["roles"]:
                people[program] += staff
                overhead[program] += staff * (prep + handover)
            total = 0
            for program, repeats, demo, reset in data["shows"]:
                total += repeats * (people[program] * (demo + reset) + overhead[program])
            append(total)
        elif kind == "ranges":
            n = data["n"]
            total = 3 * data["prep"] + (n + 2) * data["briefing"] + (n - 1) * data["transfer"]
            append(n * (n + 1) * total // 6)
        elif kind == "step":
            append(_rotation(*data))
        elif kind == "walk":
            append(_relief(*data))
        else:
            raise ValueError("Unknown museum report")
    return tuple(answers)
