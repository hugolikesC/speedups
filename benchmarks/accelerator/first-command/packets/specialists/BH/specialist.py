"""One-shot totals for the tile workshop's four production checks."""

from itertools import accumulate


def _line(state, schedule, ticks):
    if not ticks:
        return state
    period = len(schedule)
    rates = [matrix[1][-1] for matrix in schedule]
    laps, phase = divmod(ticks, period)
    started = laps * sum(rates) + sum(rates[:phase])
    backlog = state[0] - started

    stations = len(state) - 2
    if not stations:
        return backlog, state[-1] + started

    # Station zero holds the most recent intake. A station not reached
    # by that stream yet still holds a shifted initial batch.
    held = [rates[(phase - 1 - i) % period] if i < ticks else state[1 + i - ticks]
            for i in range(stations)]
    finished = sum(state) - backlog - sum(held)
    return (backlog, *held, finished)


def _drum(nxt, cost, queries):
    size = len(cost)
    leader = nxt[-1]
    width = size - leader
    prefix = list(accumulate(cost, initial=0))
    lap = prefix[size] - prefix[leader]
    results = []
    for start, ticks in queries:
        stop = start + ticks
        if stop < size:
            results.append((stop, prefix[stop] - prefix[start]))
        else:
            # The leader occurs once. Only the suffix can repeat.
            laps, offset = divmod(stop - leader, width)
            stop = leader + offset
            results.append((stop, prefix[stop] - prefix[start] + laps * lap))
    return tuple(results)


def solve(jobs):
    """Evaluate each job independently, preserving complete and partial lots."""
    out = []
    for kind, _, data in jobs:
        if kind == "sum":
            trays = data["trays"]
            # Edition numbers start at one. Each has at least one tray.
            parts = [0] * (len(trays) + 1)
            for edition, discs, cubes, pawns in trays:
                parts[edition] += discs + cubes + pawns
            total = 0
            for edition, cartons, capacity, samples in data["orders"]:
                total += (cartons * capacity + samples) * parts[edition]
            out.append(total)
        elif kind == "ranges":
            # Each face occurs with every other face, plus twice on its double.
            n = data["n"]
            out.append(n * (n * n - 1) // 2 * data["copies"])
        elif kind == "step":
            out.append(_line(*data))
        elif kind == "walk":
            out.append(_drum(*data))
        else:
            raise ValueError("unknown production check")
    return tuple(out)
