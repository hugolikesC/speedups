"""Exact batch evaluation for the ski area's four grooming reports."""


def _snow(values):
    # Prefix areas give the dispatched area at each ten-millimetre threshold.
    area = [0] * 10
    for trigger, length, width, excluded in values["trails"]:
        area[trigger // 10] += length * width - excluded
    for level in range(3, 10):
        area[level] += area[level - 1]
    result = 0
    for depth, snowfall, settlement, thaw in values["storms"]:
        covered = area[9] if depth >= 90 else area[depth // 10]
        result += covered * (depth + snowfall - settlement - thaw)
    return result


def _passes(state, schedule, ticks):
    if not ticks:
        return state
    span = schedule[0][0][1]
    dimension = len(state)
    count = len(schedule)
    remaining = ticks + count - 1
    width = fuel = 0
    for step in schedule:
        uses = remaining // count
        width += step[2][-1] * uses
        if dimension == 5:
            fuel += step[4][-1] * uses
        remaining -= 1

    x, direction, y = state[0], state[1], state[2] + width
    # Two successive signed distances cancel in both position and fuel.
    if ticks & 1:
        x += span * direction
        direction = -direction
    if dimension == 3:
        return x, direction, y
    area = state[3] + span * width
    if dimension == 4:
        return x, direction, y, area
    return x, direction, y, area, state[4] + fuel + x - state[0]


def _walk(successor, seconds, requests):
    if len(requests) == 1:
        # With no later lookup, skip whole laps at the first return.
        start, ticks = requests[0]
        node = start
        done = elapsed = 0
        while done < ticks:
            elapsed += seconds[node]
            node = successor[node]
            done += 1
            if node == start:
                laps = ticks // done
                done *= laps
                elapsed *= laps
        return ((node, elapsed),)

    n = len(successor)
    paths = [None] * n
    position = [0] * n
    before = [0] * n
    answers = []
    for start, ticks in requests:
        if ticks == 0:
            answers.append((start, 0))
            continue
        path = paths[start]
        if path is None:
            # A cycle shares one list of stops with its lap time at the end.
            path = []
            node = start
            elapsed = 0
            while paths[node] is None:
                paths[node] = path
                position[node] = len(path)
                before[node] = elapsed
                path.append(node)
                elapsed += seconds[node]
                node = successor[node]
            path.append(elapsed)
        laps, offset = divmod(position[start] + ticks, len(path) - 1)
        end = path[offset]
        answers.append((end, laps * path[-1] + before[end] - before[start]))
    return tuple(answers)


def solve(jobs):
    results = []
    for kind, _, data in jobs:
        if kind == "walk":
            value = _walk(*data)
        elif kind == "step":
            value = _passes(*data)
        elif kind == "sum":
            value = _snow(data)
        elif kind == "ranges":
            # The four nonnegative gaps in a wedge have equal mean (n-1)/4.
            m = data["n"] + 1
            six_visits = m * (m * m - 1)
            rate = data["climb"] + 2 * data["side"] + 3 * data["haul"]
            value = six_visits * (4 * data["setup"] + (m - 2) * rate) // 24
        else:
            raise ValueError("unknown job")
        results.append(value)
    return tuple(results)
