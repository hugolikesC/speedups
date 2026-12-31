"""One-call calculations for the pottery studio's four job schemas."""

from itertools import accumulate


def _kiln(data):
    (dry, bisque, ready, cents), schedule, ticks = data
    width = len(schedule)
    if ticks < width + 2:
        # A dispatch may still have missed the initial dry or bisque stock.
        for tick in range(ticks):
            phase = schedule[tick % width]
            if phase[1][0]:
                bisque += dry
                dry = 0
            elif phase[2][1]:
                ready += bisque
                bisque = 0
            else:
                cents += ready * phase[3][2]
                ready = 0
            dry += phase[0][4]
        return dry, bisque, ready, cents

    # Every rotation has now included a complete fire, glaze, dispatch.
    rounds, end = divmod(ticks, width)
    a = schedule[0][0][4]
    b = schedule[1][0][4]
    abc = a + b + schedule[2][0][4]
    period = abc + schedule[3][0][4] if width == 4 else abc
    stock = dry + bisque + ready + rounds * period + (0, a, a + b, abc)[end]

    # Negative indices wrap into the preceding copy of the schedule.
    last = schedule[end - 1]
    dry = last[0][4]
    bisque = ready = 0
    price = last[3][2]
    if price:  # Dispatch leaves only arrivals from the last three shifts.
        dry += schedule[end - 2][0][4] + schedule[end - 3][0][4]
    elif last[2][1]:  # Glazing leaves one period of output ready to ship.
        dry += schedule[end - 2][0][4]
        ready = period
        price = schedule[end][3][2]
    else:  # The first of two fires still has its own arrivals to process.
        bisque = period - dry if schedule[end][1][0] else period
        price = schedule[end - 2][3][2] or schedule[end - 3][3][2]
    return dry, bisque, ready, cents + price * (stock - dry - bisque - ready)


def _picking(data):
    nxt, cost, queries = data
    ring = nxt.index(0) + 1
    prefix = tuple(accumulate(cost, initial=0))
    lap = prefix[ring]
    answers = []
    for pos, steps in queries:
        seconds = 0
        while pos >= ring and steps:
            seconds += cost[pos]
            pos = nxt[pos]
            steps -= 1
        if steps:
            turns, dest = divmod(pos + steps, ring)
            seconds += turns * lap + prefix[dest] - prefix[pos]
            pos = dest
        answers.append((pos, seconds))
    return tuple(answers)


def solve(jobs):
    """Return the ordered results for a batch from the studio generator."""
    results = []
    for kind, _, data in jobs:
        if kind == "sum":
            catalogue = data["catalogue"]
            grams = 0
            for sku, pieces, spares, handles in data["orders"]:
                _, body, trim, handle = catalogue[sku - 100]
                grams += (pieces + spares) * (body + trim + handles * handle)
            results.append(grams)
        elif kind == "ranges":
            n, edge = data["n"], data["edge"]
            pairs = n * (n - 1) // 2
            area = edge * edge + 8 * (n - 2) * (edge + 3 * (n - 1))
            results.append(data["copies"] * pairs * area)
        elif kind == "step":
            results.append(_kiln(data))
        else:
            results.append(_picking(data))
    return tuple(results)
