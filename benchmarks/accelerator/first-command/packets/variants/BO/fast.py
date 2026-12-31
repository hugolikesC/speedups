"""Single-batch estimates for the stepped shelving workshop."""


def _factory(initial, shifts, ticks):
    if not ticks:
        return initial
    stations = len(initial) - 1
    period = len(shifts)
    if period == 1 and ticks >= stations:
        supply = shifts[0][0][-1]
        stock = sum(initial) + (ticks - stations) * supply + ticks * shifts[0][-1][-1]
        return (supply,) * stations + (stock,)

    state = list(initial)
    # Leave one forced advance per station in the suffix. Two starting
    # states with the same total then give exactly the same final state.
    skip = (ticks - 1) // period + 1 - stations
    if skip > 0:
        drift = 0
        for shift in shifts:
            drift += shift[0][-1] + shift[-1][-1]
        state[-1] += skip * drift
        ticks -= skip * period

    backwards = range(stations - 1, -1, -1)
    for tick in range(ticks):
        phase = tick % period
        shift = shifts[phase]
        state[-1] += shift[-1][-1]
        if not phase:
            finished = state.pop(-2)
            state[-1] += finished
            state.insert(0, shift[0][-1])
        else:
            for i in backwards:
                if shift[i + 1][i]:
                    state[i + 1] += state[i]
                    state[i] = 0
            state[0] += shift[0][-1]
    return tuple(state)


def _trips(nxt, costs, queries):
    requests = iter(queries)
    _, length = next(requests)
    lap = sum(costs[:length])
    result = [(0, lap)]
    for stop, ticks in requests:
        elapsed = 0
        while stop >= length and ticks:
            elapsed += costs[stop]
            stop = nxt[stop]
            ticks -= 1
        if ticks:
            laps, end = divmod(stop + ticks, length)
            elapsed += laps * lap
            if end >= stop:
                elapsed += sum(costs[stop:end])
            else:
                elapsed -= sum(costs[end:stop])
            stop = end
        result.append((stop, elapsed))
    return tuple(result)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            units = [0, 0, 0, 0, 0]
            for row in data["orders"]:
                units[row[0]] += row[1]
            price = 0
            for row in data["fittings"]:
                price += row[1] * row[2] * units[row[0]]
            answers.append(price)
        elif kind == "ranges":
            n = data["n"]
            length = 3 * data["span"] + 6 * data["depth"]
            length += 2 * (n - 1) * (data["gain"] - data["taper"])
            answers.append(data["copies"] * n * (n + 1) * length // 6)
        elif kind == "step":
            answers.append(_factory(*data))
        elif kind == "walk":
            answers.append(_trips(*data))
        else:
            raise ValueError("unknown workshop operation")
    return tuple(answers)
