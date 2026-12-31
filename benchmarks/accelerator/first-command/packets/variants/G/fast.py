"""One-pass batch calculations for the publisher's four reports."""

from itertools import accumulate


def _press(nxt, cost, queries):
    end = len(cost)
    first = nxt[-1]
    period = end - first
    if len(queries) == 1:
        start, steps = queries[0]
        stop = start + steps
        if stop < end:
            return ((stop, sum(cost[start:stop])),)
        laps, extra = divmod(stop - end, period)
        delay = sum(cost[start:]) + sum(cost[first:first + extra])
        if laps:
            delay += laps * sum(cost[first:])
        return ((first + extra, delay),)

    prefix = list(accumulate(cost, initial=0))
    cycle = prefix[end] - prefix[first]
    answers = []
    for start, steps in queries:
        stop = start + steps
        delay = -prefix[start]
        if stop >= end:
            laps = (stop - first) // period
            stop -= laps * period
            delay += laps * cycle
        answers.append((stop, delay + prefix[stop]))
    return tuple(answers)


def _accounts(state, schedule, weeks):
    if not weeks:
        return state
    stock, demand, due, cash = state
    balance = cash + due
    repeats, last = divmod(weeks - 1, len(schedule))
    visits = repeats + 1
    for delivery, forecast, invoice, payment in schedule:
        billed = invoice[1] * demand
        stock += visits * (delivery[4] - demand)
        balance += visits * (billed + payment[1] * demand + payment[4])
        demand += forecast[4]
        if last == 0:
            final, due = demand, billed
            if not repeats:
                break
            visits = repeats
        last -= 1
    return stock, final, due, balance - due


def solve(jobs):
    out = []
    for kind, _, data in jobs:
        if kind == "sum":
            catalogue = data["books"]
            base = catalogue[0][0]
            value = 0
            for code, count, price, postage in data["orders"]:
                _, printing, royalty, packing = catalogue[code - base]
                value += (price - printing - royalty) * count - (postage + packing)
        elif kind == "ranges":
            n = data["n"]
            net = data["growth"] - data["sales"]
            value = data["storage"] * n * (n + 1) * (3 * data["initial"] + net * (n - 1)) // 6
        elif kind == "step":
            value = _accounts(*data)
        elif kind == "walk":
            value = _press(*data)
        else:
            raise ValueError(kind)
        out.append(value)
    return tuple(out)
