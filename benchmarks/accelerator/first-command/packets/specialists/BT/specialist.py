"""One-shot calculations for the packer's four fixed reports."""

from itertools import accumulate


def _bands(data):
    orders, bands = data["orders"], data["bands"]
    base = bands[0][0]
    total = 0
    if len(orders) <= len(bands):
        for code, cartons, packs, extra in orders:
            _, width, depth, seam = bands[code - base]
            total += (cartons * packs + extra) * (2 * (width + depth) + seam)
    else:
        lengths = [2 * (w + d) + seam for _, w, d, seam in bands]
        for code, cartons, packs, extra in orders:
            total += (cartons * packs + extra) * lengths[code - base]
    return total


def _line(data):
    state, schedule, ticks = data
    if not ticks:
        return state
    period = len(schedule)
    cycles, tail = divmod(ticks, period)
    stock = state[0]
    for i, matrix in enumerate(schedule):
        stock -= (cycles + (i < tail)) * matrix[1][-1]

    # Buffer j holds the feed from j minutes ago, or state[j - ticks]
    # if fewer than j minutes have passed.
    first = schedule[tail - 1][1][-1]
    rest = sum(state) - stock - first
    if len(state) == 3:
        return stock, first, rest
    second = schedule[(tail - 2) % period][1][-1] if ticks >= 2 else state[1]
    rest -= second
    if len(state) == 4:
        return stock, first, second, rest
    third = schedule[(tail - 3) % period][1][-1] if ticks >= 3 else state[3 - ticks]
    return stock, first, second, third, rest - third


def _cutters(data):
    nxt, lengths, queries = data
    prefix = list(accumulate(lengths, initial=0))
    by_position = []
    for end, restart in enumerate(nxt, 1):
        if restart != end:
            # Include each leader position in its cutter's lookup table.
            cycle = end, restart, end - restart, prefix[end] - prefix[restart]
            by_position.extend([cycle] * (end - len(by_position)))

    results = []
    for start, ticks in queries:
        end, restart, period, lap = by_position[start]
        target = start + ticks
        extra = 0
        if target >= end:
            wraps = (target - restart) // period
            target -= wraps * period
            extra = wraps * lap
        results.append((target, prefix[target] - prefix[start] + extra))
    return tuple(results)


def solve(jobs):
    results = []
    for kind, _, data in jobs:
        if kind == "sum":
            result = _bands(data)
        elif kind == "ranges":
            n = data["n"]
            pairs = n * (n + 1) // 2
            result = pairs * (2 * data["pitch"] * (n + 1) + data["seam"]) * data["copies"]
        elif kind == "step":
            result = _line(data)
        elif kind == "walk":
            result = _cutters(data)
        else:
            raise ValueError(kind)
        results.append(result)
    return tuple(results)
