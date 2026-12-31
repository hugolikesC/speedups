"""Direct calculations for the four grocery packing reports."""

from itertools import accumulate


def _line(state, schedule, ticks):
    if not ticks:
        return state
    period = len(schedule)
    if period == 1:
        last = previous = third = schedule[0][1][-1]
        sent = ticks * last
    else:
        laps, tail = divmod(ticks, period)
        # Read a full period backwards, starting at the most recent feed.
        last = schedule[tail - 1][1][-1]
        previous = schedule[tail - 2][1][-1]
        third = schedule[tail - 3][1][-1] if period >= 3 else last
        volume = last + previous
        if period >= 3:
            volume += third
        if period == 4:
            volume += schedule[tail - 4][1][-1]
        sent = laps * volume
        if tail:
            sent += last
        if tail >= 2:
            sent += previous
        if tail == 3:
            sent += third

    stock = state[0] - sent
    rest = sum(state) - stock - last
    if len(state) == 3:
        return stock, last, rest
    if ticks == 1:
        previous = state[1]
    rest -= previous
    if len(state) == 4:
        return stock, last, previous, rest
    if ticks < 3:
        third = state[3 - ticks]
    return stock, last, previous, third, rest - third


def _cutters(nxt, lengths, queries):
    prefix = list(accumulate(lengths, initial=0))
    answers = []
    for start, ticks in queries:
        # A cutter advances contiguously until its one backward edge.
        end = start
        while (restart := nxt[end]) > end:
            end = restart
        target = start + ticks
        total = -prefix[start]
        if target > end:
            period = end + 1 - restart
            laps = (target - restart) // period
            target -= laps * period
            total += laps * (prefix[end + 1] - prefix[restart])
        answers.append((target, total + prefix[target]))
    return tuple(answers)


def solve(jobs):
    results = []
    for kind, _, data in jobs:
        if kind == "sum":
            bands = data["bands"]
            base = bands[0][0]
            value = 0
            for code, cartons, packs, extra in data["orders"]:
                _, width, depth, seam = bands[code - base]
                value += (cartons * packs + extra) * (2 * (width + depth) + seam)
        elif kind == "ranges":
            side = data["n"] + 1
            pairs = side * (side - 1) // 2
            value = pairs * (2 * data["pitch"] * side + data["seam"]) * data["copies"]
        elif kind == "step":
            value = _line(*data)
        elif kind == "walk":
            value = _cutters(*data)
        else:
            raise ValueError(kind)
        results.append(value)
    return tuple(results)
