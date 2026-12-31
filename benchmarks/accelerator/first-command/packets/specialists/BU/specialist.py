"""One-shot dispatch board totals for the fixed town bus schemas."""

from itertools import accumulate


def _route(nxt, cost, queries):
    # The first jump to zero closes the route. Any higher IDs form one
    # approach ending at the terminal named by the last successor.
    loop = nxt.index(0) + 1
    size = len(nxt)
    prefix = list(accumulate(cost, initial=0))
    circuit = prefix[loop]
    answers = []
    for start, ticks in queries:
        stop = start + ticks
        before = prefix[start]
        if start >= loop:
            if stop < size:
                answers.append((stop, prefix[stop] - before))
                continue
            entry = nxt[-1]
            before += prefix[entry] - prefix[size]
            stop += entry - size
        laps, stop = divmod(stop, loop)
        answers.append((stop, laps * circuit + prefix[stop] - before))
    return tuple(answers)


def _dispatch(state, schedule, ticks):
    if ticks == 0:
        return state
    line = list(state[:-1])
    total = state[-1]
    fleet = len(line)
    phases = len(schedule)

    if ticks >= 12:
        if fleet % phases == 0:
            # Each bus always returns under the same traffic adjustment.
            rounds, tail = divmod(ticks, fleet)
            for i, old in enumerate(line):
                visits = rounds + (i < tail)
                drift = schedule[i % phases][-2][-1]
                line[i] = old + visits * drift
                total += visits * old + visits * (visits - 1) // 2 * drift
            return (*line[tail:], *line[:tail], total)

        # After a common multiple both the bus order and the phase reset.
        block = phases if phases % fleet == 0 else phases * fleet
        if ticks >= 3 * block:
            copies, ticks = divmod(ticks, block)
            first = 0
            for matrix in schedule * (block // phases):
                old = line.pop(0)
                first += old
                line.append(old + matrix[-2][-1])

            # Each bus gains the same individual increment on every copy.
            change = 0
            for i, value in enumerate(line):
                gain = value - state[i]
                change += gain
                line[i] = value + (copies - 1) * gain
            slope = (block // fleet) * change
            total += copies * first + copies * (copies - 1) // 2 * slope

    # Short queues have at most four entries. Only the return offset varies.
    runs, partial = divmod(ticks, phases)
    for matrix in schedule * runs + schedule[:partial]:
        old = line.pop(0)
        total += old
        line.append(old + matrix[-2][-1])
    return (*line, total)


def solve(jobs):
    """Evaluate the supplied jobs in order with no data retained across calls."""
    results = []
    for kind, _, data in jobs:
        if kind == "sum":
            rates = data["rates"]
            invoice = 0
            for code, trips, km, minutes in data["duties"]:
                _, base, distance, time = rates[code - 1]
                invoice += trips * (base + km * distance + minutes * time)
            results.append(invoice)
        elif kind == "ranges":
            n = data["n"]
            weighted = (n + 1) * data["leg"] + (n - 2) * data["dwell"]
            results.append(n * (n - 1) * weighted // 6)
        elif kind == "walk":
            results.append(_route(*data))
        else:
            results.append(_dispatch(*data))
    return tuple(results)
