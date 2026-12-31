"""Exact freight margins on contiguous round trips with repair feeders."""

from itertools import accumulate


def solve(nxt, cost, queries):
    if not queries:
        return ()
    n = len(nxt)
    if n == 1:
        shunt = cost[0]
        return tuple((0, steps * shunt) for _, steps in queries)

    # A query can touch only one round trip, with at most 24 regular legs.
    # Avoid a network-sized directory when only a few legs can be requested.
    sparse = 24 * len(queries) < n
    directory = None
    answers = []
    append = answers.append
    for start, steps in queries:
        car = start
        paid = 0
        if steps <= 4:
            for _ in range(steps):
                paid += cost[car]
                car = nxt[car]
            append((car, paid))
            continue

        if directory is None:
            directory = {} if sparse else [None] * n
        route = directory.get(car) if sparse else directory[car]
        if route is None:
            # Both a feeder and the final return leg point backwards.
            # Only the final return has an incoming leg from car - 1.
            while steps and nxt[car] < car and nxt[car - 1] != car:
                paid += cost[car]
                car = nxt[car]
                steps -= 1
            if not steps:
                append((car, paid))
                continue
            if car != start:
                route = directory.get(car) if sparse else directory[car]
            if route is None:
                last = car
                while nxt[last] > last:
                    last += 1
                base = nxt[last]
                stop = last + 1
                length = stop - base
                prefix = tuple(accumulate(cost[base:stop], initial=0))
                route = base, length, prefix[-1], prefix
                if sparse:
                    directory[car] = route
                else:
                    directory[base:stop] = [route] * length

        base, length, lap, prefix = route
        offset = car - base
        turns, end = divmod(offset + steps, length)
        append((base + end, paid + turns * lap + prefix[end] - prefix[offset]))
    return tuple(answers)
