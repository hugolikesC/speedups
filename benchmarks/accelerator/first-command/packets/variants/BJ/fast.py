"""Batch calculations for a touring orchestra's staging plans."""


def _padding(lots, pads):
    # The first lot for family f sits at index f. If these are all
    # the lots, each cut can be charged immediately.
    total = 0
    if len(lots) == pads[-1][0] + 1:
        for family, a, b, c in pads:
            _, units, length, width = lots[family]
            total += units * (length * a + width * b + c)
        return total

    # Collapse consecutive cuts into one triple per family.
    rates = []
    current = a = b = c = 0
    for family, u, v, w in pads:
        if family != current:
            rates.append((a, b, c))
            current, a, b, c = family, u, v, w
        else:
            a += u
            b += v
            c += w
    rates.append((a, b, c))
    for family, units, length, width in lots:
        a, b, c = rates[family]
        total += units * (length * a + width * b + c)
    return total


def _delivery(state, schedule, ticks):
    if not ticks:
        return state
    period = len(schedule)
    gates = len(state) - 2
    if period == 1:
        batch = schedule[0][1][-1]
        truck = state[0] - ticks * batch
    else:
        rounds, tail = divmod(ticks, period)
        truck = state[0]
        for phase, matrix in enumerate(schedule):
            truck -= matrix[1][-1] * (rounds + (phase < tail))
    if not gates:
        return truck, state[1] + (state[0] - truck)
    if period == 1:
        # Every gate must open during a period, hence on every tick.
        moved = min(ticks, gates)
        pending = (batch,) * moved + state[1:1 + gates - moved]
        return (truck, *pending, sum(state) - truck - sum(pending))

    result = [truck]
    previous = 0
    for end in range(1, gates + 1):
        # Trace the prefix of waiting stations backwards. Each release
        # enters this prefix. Opening its last gate shrinks it by one.
        gate, t, waiting = end, ticks, 0
        while gate and t:
            t -= 1
            matrix = schedule[t % period]
            waiting += matrix[1][-1]
            gate -= matrix[gate + 1][gate]
        if gate:
            waiting += sum(state[1:gate + 1])
        result.append(waiting - previous)
        previous = waiting
    result.append(sum(state) - truck - previous)
    return tuple(result)


def _trips(nxt, cost, queries):
    # The first trip always starts at the dock and completes one lap.
    period = queries[0][1]
    if len(queries) == 1:
        return ((0, sum(cost[:period])),)
    before = [0] * period
    lap = 0
    for i in range(period):
        before[i] = lap
        lap += cost[i]
    replies = [(0, lap)]
    for pos, ticks in queries[1:]:
        paid = 0
        while ticks and pos >= period:
            paid += cost[pos]
            pos = nxt[pos]
            ticks -= 1
        if ticks:
            laps, dest = divmod(pos + ticks, period)
            paid += laps * lap + before[dest] - before[pos]
            pos = dest
        replies.append((pos, paid))
    return tuple(replies)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "ranges":
            n = data["n"]
            # Row i has i+1 bays with mean bay index i/2.
            slope = 2 * data["rowgap"] + data["baygap"]
            answers.append(n * (n + 1) * (data["dock"] * 3 + (n - 1) * slope) // 3)
        elif kind == "sum":
            answers.append(_padding(data["lots"], data["pads"]))
        elif kind == "step":
            answers.append(_delivery(*data))
        elif kind == "walk":
            answers.append(_trips(*data))
        else:
            raise ValueError("unknown job")
    return tuple(answers)
