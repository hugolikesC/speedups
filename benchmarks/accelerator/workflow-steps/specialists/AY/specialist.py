"""Exact changes in scheduled seconds for the sightseeing bus layout."""

from itertools import accumulate


def _few(nxt, cost, queries):
    """Answer a small batch without building an index of every district."""
    out = []
    for block, steps in queries:
        if steps == 1:
            out.append((nxt[block], cost[block]))
            continue
        total = 0
        if steps <= 8:
            for _ in range(steps):
                total += cost[block]
                block = nxt[block]
        else:
            # At most a pickup, an approach and a rotation, or a partial
            # rotation followed by one full rotation from the hub.
            while steps:
                last = block
                while nxt[last] > last:
                    last += 1
                width = last + 1 - block
                if steps < width:
                    total += sum(cost[block:block + steps])
                    block += steps
                    break
                charge = sum(cost[block:last + 1])
                if nxt[last] == block:
                    laps, offset = divmod(steps, width)
                    total += laps * charge + sum(cost[block:block + offset])
                    block += offset
                    break
                total += charge
                steps -= width
                block = nxt[last]
        out.append((block, total))
    return tuple(out)


def solve(nxt, cost, queries):
    """Return the next bus block and the signed total for each request."""
    if not queries:
        return ()
    if queries[0][1] == 0 and all(k == 0 for _, k in queries):
        return queries
    if len(nxt) == 1:
        seconds = cost[0]
        return tuple((0, seconds * k) for _, k in queries)
    if len(queries) * 32 <= len(nxt) or queries[0][1] <= 8:
        return _few(nxt, cost, queries)

    # Every run ends at its only backward or stationary transition.
    # One descriptor is shared by all starts in a run.
    prefix = list(accumulate(cost, initial=0))
    routes = []
    start = 0
    for end, target in enumerate(nxt, 1):
        if target == end:
            continue
        if target == start:
            # Repeating rotation. Absolute block numbers give its phase.
            hub = start
            period = end - start
            lap = prefix[end] - prefix[hub]
            origin = hub
            correction = 0
        elif target == hub:
            # The common approach leads directly into the rotation.
            approach_length = end - start
            approach_cost = prefix[end] - prefix[start]
            origin = end
            correction = prefix[end] - prefix[hub]
        else:
            # All hotel runs in this district lead to the same approach.
            origin = end + approach_length
            correction = prefix[end] + approach_cost - prefix[hub]
        routes.extend([(origin, hub, period, lap, correction)] * (end - start))
        start = end

    out = []
    for block, steps in queries:
        origin, hub, period, lap, correction = routes[block]
        phase = steps + block - origin
        if phase >= 0:
            laps, offset = divmod(phase, period)
            final = hub + offset
            total = laps * lap + prefix[final] - prefix[block] + correction
        else:
            # Still before the hub. Pickup and approach have at most
            # six and three blocks respectively, so at most eight steps.
            final = block
            total = 0
            for _ in range(steps):
                total += cost[final]
                final = nxt[final]
        out.append((final, total))
    return tuple(out)
