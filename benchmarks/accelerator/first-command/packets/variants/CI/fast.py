"""One batch of museum display calculations."""


def _fit(mounts, bays):
    total = 0
    if len(mounts) <= 3 or len(bays) <= 3:
        for minimum, copies, base, gap in mounts:
            used = base + gap
            subtotal = 0
            for height, count, width, trim in bays:
                if height >= minimum:
                    subtotal += count * (width - trim - used)
            total += copies * subtotal
        return total

    # All bays are at most 1000 mm high.
    pending = iter(sorted(mounts))
    minimum, copies, base, gap = next(pending)
    units = occupied = 0
    for height, count, width, trim in sorted(bays):
        while minimum <= height:
            units += copies
            occupied += copies * (base + gap)
            minimum, copies, base, gap = next(pending, (1001, 0, 0, 0))
        total += count * ((width - trim) * units - occupied)
    return total


def _light(state, program, ticks):
    if not ticks:
        return state
    cycles, extra = divmod(ticks, len(program))
    delta = 0
    for phase in program:
        delta += phase[0][-1]
    lamp = state[0] + cycles * delta
    # Sum the pre-update readings at phase zero over the complete cycles.
    light = cycles * (state[0] + lamp - delta) // 2
    result = list(state)
    shelves = range(1, len(state))
    for i, phase in enumerate(program):
        weight = light
        visits = cycles
        if i < extra:
            weight += lamp
            lamp += phase[0][-1]
            visits += 1
        elif not cycles:
            break
        for j in shelves:
            row = phase[j]
            result[j] += row[0] * weight + row[-1] * visits
        light += cycles * phase[0][-1]
    result[0] = lamp
    return tuple(result)


def _tour(nxt, costs, queries):
    known = [None] * len(nxt)
    answers = []
    for start, ticks in queries:
        record = known[start]
        if record is None:
            if ticks < 4:
                stop = start
                elapsed = 0
                for _ in range(ticks):
                    elapsed += costs[stop]
                    stop = nxt[stop]
                answers.append((stop, elapsed))
                continue
            order, prefix = [], [0]
            record = order, prefix
            stop = start
            elapsed = 0
            while True:
                known[stop] = record
                order.append(stop)
                elapsed += costs[stop]
                prefix.append(elapsed)
                stop = nxt[stop]
                if stop == start:
                    break
            begin = 0
        else:
            order, prefix = record
            begin = order.index(start)
        laps, end = divmod(begin + ticks, len(order))
        answers.append((order[end], laps * prefix[-1] + prefix[end] - prefix[begin]))
    return tuple(answers)


def solve(jobs):
    results = []
    for kind, _, data in jobs:
        if kind == "ranges":
            n = data["n"]
            value = n * (n - 1) * (3 * data["settle"] + 2 * data["pace"] * (n + 1)) // 6
        elif kind == "sum":
            value = _fit(data["mounts"], data["bays"])
        elif kind == "step":
            value = _light(*data)
        else:
            value = _tour(*data)
        results.append(value)
    return tuple(results)
