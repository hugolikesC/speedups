"""Single-batch pottery calculations using the supplied studio layout."""


def _production(state, schedule, ticks):
    dry, fired, ready, cents = state
    width = len(schedule)
    if ticks < width + 2:
        for i in range(ticks):
            phase = schedule[i % width]
            if phase[1][0]:
                fired += dry
                dry = 0
            elif phase[2][1]:
                ready += fired
                fired = 0
            else:
                cents += ready * phase[3][2]
                ready = 0
            dry += phase[0][4]
        return dry, fired, ready, cents

    # Read the last three deliveries once, relative to the final shift.
    rounds, end = divmod(ticks, width)
    last = schedule[end - 1]
    prior = schedule[end - 2]
    older = schedule[end - 3]
    following = schedule[end]
    one = last[0][4]
    two = one + prior[0][4]
    three = two + older[0][4]
    period = three + following[0][4] if width == 4 else three
    total = dry + fired + ready + rounds * period
    if end:
        total += one if end == 1 else two if end == 2 else three

    # Price the difference between received and outstanding units.
    price = last[3][2]
    if price:
        return three, 0, 0, cents + price * (total - three)
    if last[2][1]:
        return two, 0, period, cents + following[3][2] * (total - two - period)
    waiting = period - one if following[1][0] else period
    price = prior[3][2] or older[3][2]
    return one, waiting, 0, cents + price * (total - one - waiting)


def _pick(nxt, costs, queries):
    ring = nxt.index(0) + 1
    lap = sum(costs[:ring])
    answers = []
    for at, count in queries:
        elapsed = 0
        while at >= ring and count:
            elapsed += costs[at]
            at = nxt[at]
            count -= 1
        if count:
            turns, end = divmod(at + count, ring)
            elapsed += turns * lap
            if end > at:
                elapsed += sum(costs[at:end])
            elif end < at:
                elapsed -= sum(costs[end:at])
            at = end
        answers.append((at, elapsed))
    return tuple(answers)


def solve(jobs):
    results = []
    for kind, _, data in jobs:
        if kind == "sum":
            forms = data["catalogue"]
            first = forms[0][0]
            amount = 0
            for key, units, spare, handles in data["orders"]:
                _, clay, trim, handle = forms[key - first]
                amount += (units + spare) * (clay + trim + handles * handle)
            results.append(amount)
        elif kind == "ranges":
            n = data["n"]
            edge = data["edge"]
            mean = edge * edge + 8 * (n - 2) * (edge + 3 * n - 3)
            results.append(data["copies"] * n * (n - 1) * mean // 2)
        elif kind == "step":
            results.append(_production(*data))
        else:
            results.append(_pick(*data))
    return tuple(results)
