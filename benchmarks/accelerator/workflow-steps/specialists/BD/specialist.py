"""Batch forecasts for aisle patrols with short, one-time spill jobs."""


def _index(start, nxt, cost, records):
    # A spill job has at most ten waypoints followed by one return gate.
    lookup = records.get if type(records) is dict else records.__getitem__
    trail = []
    x = start
    for _ in range(11):
        trail.append(x)
        x = nxt[x]
        record = lookup(x)
        if record is not None:
            break

    if record is None:
        # x is on an unseen patrol. Store one signed prefix per position.
        route = []
        prefix = [0]
        y = x
        total = 0
        while True:
            records[y] = len(route), total, route, prefix
            route.append(y)
            total += cost[y]
            prefix.append(total)
            y = nxt[y]
            if y == x:
                break
        record = lookup(start)
        if record is not None:
            return record
        # Remove any patrol positions crossed by the initial probe.
        while lookup(trail[-1]) is not None:
            x = trail.pop()
        record = lookup(x)

    # Extend the patrol coordinates backwards through the unpaid approach.
    phase, paid, route, prefix = record
    for y in reversed(trail):
        phase -= 1
        paid -= cost[y]
        record = phase, paid, route, prefix
        records[y] = record
    return record


def solve(nxt, cost, queries):
    answers = []
    records = None
    for start, steps in queries:
        if steps < 11:
            x, total = start, 0
            for _ in range(steps):
                total += cost[x]
                x = nxt[x]
            answers.append((x, total))
            continue
        if records is None:
            if len(nxt) > 16 * len(queries):
                records = {}
                lookup = records.get
            else:
                records = [None] * len(nxt)
                lookup = records.__getitem__
        record = lookup(start)
        if record is None:
            record = _index(start, nxt, cost, records)
        phase, paid, route, prefix = record
        turns, index = divmod(steps + phase, len(route))
        total = turns * prefix[-1] + prefix[index] - paid
        answers.append((route[index], total))
    return tuple(answers)
