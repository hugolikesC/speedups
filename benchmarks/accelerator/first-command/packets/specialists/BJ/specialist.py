"""One shipment desk batch for the triangular orchestra staging plan."""

from itertools import accumulate


def _packing(lots, pads):
    # Pad families are emitted in order with dense, zero-based codes.
    size = pads[-1][0] + 1
    lengths = [0] * size
    widths = [0] * size
    extras = [0] * size
    for family, long_strips, short_strips, allowance in pads:
        lengths[family] += long_strips
        widths[family] += short_strips
        extras[family] += allowance

    total = 0
    for family, units, length, width in lots:
        total += units * (length * lengths[family] + width * widths[family] + extras[family])
    return total


def _transfers(state, schedule, ticks):
    if not ticks:
        return state

    # The truck changes by the same signed offsets each period.
    changes = [0]
    for matrix in schedule:
        changes.append(changes[-1] + matrix[0][-1])
    period = len(schedule)
    rounds, phase = divmod(ticks, period)
    previous = state[0] + rounds * changes[-1] + changes[phase]
    result = [previous]

    # Find the total through each intermediate checkpoint. An opening
    # copies the preceding prefix from BEFORE the step. A hold preserves
    # this prefix. Every gate opens at least once per period.
    for checkpoint in range(1, len(state) - 1):
        gate = checkpoint
        t = ticks
        while gate and t:
            t -= 1
            gate -= schedule[t % period][gate + 1][gate]
        if gate:
            current = sum(state[:gate + 1])
        else:
            rounds, phase = divmod(t, period)
            current = state[0] + rounds * changes[-1] + changes[phase]
        result.append(current - previous)
        previous = current
    result.append(sum(state) - previous)
    return tuple(result)


def _circuit(nxt, cost, queries):
    # The first edge back to the dock closes the contiguous numbered loop.
    period = nxt.index(0) + 1
    if len(queries) == 1 and queries[0] == (0, period):
        return ((0, sum(cost[:period])),)
    prefix = list(accumulate(cost[:period], initial=0))
    lap = prefix[-1]
    replies = []
    for pos, ticks in queries:
        seconds = 0
        while pos >= period and ticks:
            seconds += cost[pos]
            pos = nxt[pos]
            ticks -= 1
        if ticks:
            laps, dest = divmod(pos + ticks, period)
            seconds += laps * lap + prefix[dest] - prefix[pos]
            pos = dest
        replies.append((pos, seconds))
    return tuple(replies)


def solve(jobs):
    """Return one materialized answer for each job in the supplied order."""
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            value = _packing(data["lots"], data["pads"])
        elif kind == "ranges":
            # Twice the bay-index sum equals the row-index sum.
            n = data["n"]
            value = n * (n + 1) * (3 * data["dock"] + (n - 1) *
                                   (2 * data["rowgap"] + data["baygap"])) // 3
        elif kind == "step":
            value = _transfers(*data)
        elif kind == "walk":
            value = _circuit(*data)
        else:
            raise ValueError("unknown shipment operation")
        answers.append(value)
    return tuple(answers)
