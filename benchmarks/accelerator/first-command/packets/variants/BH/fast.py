"""Batch calculations for the tile workshop's short production lots."""


def _pack(data):
    state, shifts, ticks = data
    if ticks == 0:
        return state

    # Each shift runs q times, with one extra run before the final phase.
    period = len(shifts)
    if period == 1:
        phase = 0
        moved = shifts[0][1][-1] * ticks
    else:
        q, phase = divmod(ticks, period)
        moved = shifts[0][1][-1] * (q + (phase > 0))
        moved += shifts[1][1][-1] * (q + (phase > 1))
        if period > 2:
            moved += shifts[2][1][-1] * (q + (phase > 2))
            if period == 4:
                moved += shifts[3][1][-1] * q

    left = state[0] - moved
    size = len(state)
    if size == 2:
        return left, state[1] + moved

    # Read the last intakes directly. Older occupied stations shift along.
    a = shifts[phase - 1][1][-1]
    rest = sum(state) - left - a
    if size == 3:
        return left, a, rest
    b = state[1] if ticks == 1 else shifts[(phase - 2) % period][1][-1]
    if size == 4:
        return left, a, b, rest - b
    c = state[3 - ticks] if ticks < 3 else shifts[(phase - 3) % period][1][-1]
    return left, a, b, c, rest - b - c


def _labels(data):
    nxt, costs, queries = data
    size = len(costs)
    head = nxt[-1]
    period = size - head
    lap = None
    results = []
    for start, steps in queries:
        end = start + steps
        total = 0
        if end >= size:
            if lap is None:
                lap = sum(costs[head:])
            rounds, offset = divmod(end - head, period)
            end = head + offset
            total = rounds * lap
        # The remaining difference of two prefix sums is one signed slice.
        if end > start:
            total += sum(costs[start:end])
        elif end < start:
            total -= sum(costs[end:start])
        results.append((end, total))
    return tuple(results)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            parts = [0] * 7
            for edition, discs, cubes, pawns in data["trays"]:
                parts[edition] += discs + cubes + pawns
            pieces = 0
            for edition, cartons, capacity, samples in data["orders"]:
                pieces += (cartons * capacity + samples) * parts[edition]
            answers.append(pieces)
        elif kind == "ranges":
            n = data["n"]
            answers.append(data["copies"] * (n * n - 1) * n // 2)
        elif kind == "step":
            answers.append(_pack(data))
        else:
            answers.append(_labels(data))
    return tuple(answers)
