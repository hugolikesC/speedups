"""Final water inventories for a set of rainwater collection tanks."""

from random import Random


def label():
    return (
        "Estimate end-of-season water in courtyard cleaning barrels",
        "Review the same season with larger storage tanks",
    )


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    # Each cell has a ten-square-metre collection roof. A wet day's
    # peak rainfall in millimetres gives ten times as many litres.
    days = []
    wet = False
    for _ in range(240):
        demand = 8 + draw(9)
        wet = draw(100) < (55 if wet else 25)
        if wet:
            peak = 10 * (1 + draw(10))
            cy, cx = draw(6), draw(6)
            slope = 12 + draw(27)
            field = bytes(max(0, 255 - slope * (abs(y - cy) + abs(x - cx)))
                          for y in range(6) for x in range(6))
        else:
            peak = 0
            field = bytes(36)
        days.append((-demand, peak, field))
    history = tuple(days)

    # Match reporting sites and initial fill percentages in the two plans.
    sites = sorted(range(36), key=lambda _: random())[:12]
    readings = tuple((site, 25 + draw(51)) for site in sites)

    def plan(capacity):
        requests = tuple((site, capacity * percent // 100)
                         for site, percent in readings)
        return "exposure", capacity, requests, history

    return {"ordinary": plan(120), "adverse": plan(2000)}


def _balance(capacity, site, history):
    # The processed suffix maps x to clamp(x + net, low, high).
    net = low = 0
    high = capacity
    for bias, scale, field in reversed(history):
        net += bias
        if scale:
            net += (scale * field[site] + 127) // 255
        if net > 0:
            if net >= high:
                return 0, high, high
            if net > low:
                low = net
        elif net < 0:
            top = net + capacity
            if top <= low:
                return 0, low, low
            if top < high:
                high = top
    return net, low, high


def special(payload):
    kind, cap, requests, rows = payload
    answers = []
    if kind == "exposure":
        summaries = {}
        for site, initial in requests:
            summary = summaries.get(site)
            if summary is None:
                summary = summaries[site] = _balance(cap, site, rows)
            net, low, high = summary
            end = initial + net
            answers.append(low if end < low else high if end > high else end)
    else:
        # Keep the remaining interface operations usable for mixed tests.
        for key, state in requests:
            if kind == "queues":
                for service, arrivals in rows:
                    state = min(cap, max(0, state + arrivals.count(key) - service))
            elif kind == "wrap":
                for sign, text in rows:
                    steps = -(-len(text) // key)
                    state = min(cap, max(0, state + sign * steps))
            else:
                raise ValueError("unknown operation")
            answers.append(state)
    return tuple(answers)
