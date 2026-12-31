"""Coin totals for numbered harbor circuits and their feeder canals."""


def _few(nxt, cost, queries):
    """Visit only requested routes. A second crossing of a lock is a lap."""
    answers = []
    for x, steps in queries:
        total = 0
        last = -1
        while steps:
            y = nxt[x]
            total += cost[x]
            steps -= 1
            if y <= x:
                if x == last:
                    turns, rest = divmod(steps, x - y + 1)
                    total += turns * (total - saved) + sum(cost[y:y + rest])
                    x = y + rest
                    break
                last = x
                saved = total
            x = y
        answers.append((x, total))
    return tuple(answers)


def solve(nxt, cost, queries):
    if not queries:
        return ()
    # The generator puts its longest request first. This only influences
    # the setup decision. Either method accepts any order of requests.
    horizon = queries[0][1]
    if horizon <= 3 or min(horizon, 80) * len(queries) <= 2 * len(nxt):
        return _few(nxt, cost, queries)

    from itertools import accumulate

    prefix = tuple(accumulate(cost, initial=0))
    channels = []
    begin = 0
    for tile, join in enumerate(nxt):
        if join > tile:
            continue
        end = tile + 1
        if join == begin:
            # The first channel of a board returns to its own beginning.
            arrival = origin = base = begin
            bias = 0
            period = end - begin
            lap = prefix[end] - prefix[begin]
        else:
            # At the join, transfer the old channel's coordinate system.
            # Arrival is the first coordinate on the main circuit. Origin
            # also accounts for entering partway around that circuit.
            _, arrival, origin, bias, base, period, lap = channels[join]
            shift = end - join
            arrival = max(join, arrival) + shift
            origin += shift
            bias += prefix[end] - prefix[join]
        record = end, arrival, origin, bias, base, period, lap
        channels.extend([record] * (end - begin))
        begin = end

    answers = []
    for start, steps in queries:
        target = start + steps
        record = channels[start]
        if target < record[0]:
            answers.append((target, prefix[target] - prefix[start]))
            continue
        end, arrival, origin, bias, base, period, lap = record
        if target >= arrival:
            turns, offset = divmod(target - origin, period)
            finish = base + offset
            extra = bias + turns * lap
        else:
            # Finish on an earlier feeder. Jump one complete canal at a time.
            while target >= end:
                join = nxt[end - 1]
                target -= end - join
                record = channels[join]
                end = record[0]
            finish = target
            extra = bias - record[3]
        answers.append((finish, prefix[finish] - prefix[start] + extra))
    return tuple(answers)
