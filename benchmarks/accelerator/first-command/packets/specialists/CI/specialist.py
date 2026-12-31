"""Batch calculations for display layouts, readings, lighting and inspections."""


def _space(mounts, bays):
    total = 0
    if len(mounts) == 1:
        minimum, copies, base, gap = mounts[0]
        needed = base + gap
        for height, count, width, trim in bays:
            if height >= minimum:
                total += count * (width - trim - needed)
        return copies * total
    if len(bays) == 1:
        height, count, width, trim = bays[0]
        usable = width - trim
        for minimum, copies, base, gap in mounts:
            if minimum <= height:
                total += copies * (usable - base - gap)
        return count * total

    # The eligible prefix only grows as bay height increases.
    ordered = sorted(mounts)
    size = len(ordered)
    i = quantity = occupied = 0
    for height, count, width, trim in sorted(bays):
        while i < size and ordered[i][0] <= height:
            _, copies, base, gap = ordered[i]
            quantity += copies
            occupied += copies * (base + gap)
            i += 1
        total += count * (quantity * (width - trim) - occupied)
    return total


def _exposure(state, program, ticks):
    if not ticks:
        return state
    cycles, tail = divmod(ticks, len(program))
    drift = sum(phase[0][-1] for phase in program) if ticks > len(program) else 0
    result = list(state)
    lamp = state[0]
    shelves = range(1, len(state))
    for i, phase in enumerate(program):
        repeats = cycles + (i < tail)
        if not repeats:
            break
        # At this phase the pre-update lamp forms an arithmetic progression.
        readings = repeats * lamp + drift * repeats * (repeats - 1) // 2
        for j in shelves:
            row = phase[j]
            result[j] += row[0] * readings + row[-1] * repeats
        change = phase[0][-1]
        result[0] += change * repeats
        lamp += change
    return tuple(result)


def _rounds(nxt, costs, queries):
    circuits = [None] * len(nxt)
    index = [0] * len(nxt)
    answers = []
    for start, ticks in queries:
        circuit = circuits[start]
        if circuit is None:
            # Every case lies on a cycle. Index it at its first request.
            stops = []
            elapsed = [0]
            circuit = stops, elapsed
            here = start
            while circuits[here] is None:
                circuits[here] = circuit
                index[here] = len(stops)
                stops.append(here)
                elapsed.append(elapsed[-1] + costs[here])
                here = nxt[here]
        else:
            stops, elapsed = circuit
        begin = index[start]
        laps, end = divmod(begin + ticks, len(stops))
        seconds = laps * elapsed[-1] + elapsed[end] - elapsed[begin]
        answers.append((stops[end], seconds))
    return tuple(answers)


def solve(jobs):
    """Use the fixed museum schemas, preserving the input order."""
    results = []
    for kind, _, data in jobs:
        if kind == "sum":
            value = _space(data["mounts"], data["bays"])
        elif kind == "ranges":
            # For each separation k there are n-k pairs.
            n = data["n"]
            value = n * (n - 1) * (3 * data["settle"] + 2 * (n + 1) * data["pace"]) // 6
        elif kind == "step":
            value = _exposure(*data)
        elif kind == "walk":
            value = _rounds(*data)
        else:
            raise ValueError("unknown museum job")
        results.append(value)
    return tuple(results)
