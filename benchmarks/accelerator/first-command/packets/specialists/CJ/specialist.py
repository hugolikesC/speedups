"""One-shot controls for the four ski grooming reports."""


def _snow(data):
    # Dispatch thresholds are 20, 30, ..., 90 mm. Later weather changes
    # the quantity but never decides whether a trail qualifies.
    trails, storms = data["trails"], data["storms"]
    if len(trails) == 1:
        trigger, length, width, excluded = trails[0]
        total = 0
        for initial, extra, settled, thawed in storms:
            if initial >= trigger:
                total += initial + extra - settled - thawed
        return (length * width - excluded) * total
    if len(storms) == 1:
        initial, extra, settled, thawed = storms[0]
        area = 0
        for trigger, length, width, excluded in trails:
            if initial >= trigger:
                area += length * width - excluded
        return area * (initial + extra - settled - thawed)

    depth = [0] * 10
    for initial, extra, settled, thawed in storms:
        depth[9 if initial >= 90 else initial // 10] += initial + extra - settled - thawed
    for i in range(8, 1, -1):
        depth[i] += depth[i + 1]
    total = 0
    for trigger, length, width, excluded in trails:
        total += (length * width - excluded) * depth[trigger // 10]
    return total


def _wedge(data):
    # lift, band - lift, row - band and n - 1 - row have equal sums.
    n = data["n"]
    rates = 3 * data["haul"] + 2 * data["side"] + data["climb"]
    return n * (n + 1) * (n + 2) * (4 * data["setup"] + (n - 1) * rates) // 24


def _lanes(data):
    state, schedule, ticks = data
    if not ticks:
        return state
    length = schedule[0][0][1]
    cycles, tail = divmod(ticks, len(schedule))
    d = len(state)
    width = fuel = 0
    for slot, matrix in enumerate(schedule):
        uses = cycles + (slot < tail)
        width += uses * matrix[2][-1]
        if d == 5:
            fuel += uses * matrix[4][-1]

    direction = state[1]
    # The extra fuel on each pass equals the signed distance travelled.
    shift = 0
    if ticks & 1:
        shift = direction * length
        direction = -direction
    end = state[0] + shift
    offset = state[2] + width
    if d == 3:
        return end, direction, offset
    area = state[3] + length * width
    if d == 4:
        return end, direction, offset, area
    return end, direction, offset, area, state[4] + fuel + shift


def _circuits(data):
    nxt, costs, queries = data
    index = [None] * len(nxt)
    answers = []
    for start, ticks in queries:
        if ticks == 0:
            answers.append((start, 0))
            continue
        entry = index[start]
        if entry is None:
            # Every section is on a cycle, with no entry paths. Record
            # its position and the time before each departure in one lap.
            route = []
            prefix = [0]
            here = start
            while True:
                index[here] = route, prefix, len(route)
                route.append(here)
                prefix.append(prefix[-1] + costs[here])
                here = nxt[here]
                if here == start:
                    break
            pos = 0
        else:
            route, prefix, pos = entry
        laps, stop = divmod(pos + ticks, len(route))
        answers.append((route[stop], laps * prefix[-1] + prefix[stop] - prefix[pos]))
    return tuple(answers)


def solve(jobs):
    """Compute a tuple of results for the fixed report schemas in input order."""
    results = []
    for kind, _, data in jobs:
        if kind == "sum":
            answer = _snow(data)
        elif kind == "ranges":
            answer = _wedge(data)
        elif kind == "step":
            answer = _lanes(data)
        elif kind == "walk":
            answer = _circuits(data)
        else:
            raise ValueError("unknown report")
        results.append(answer)
    return tuple(results)
