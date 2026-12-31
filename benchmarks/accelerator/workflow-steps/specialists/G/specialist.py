"""Signed playback drift for contiguous cinema rotations and short lead-ins."""

from itertools import accumulate


def _index(nxt, cost):
    # For a walk starting at s and ending on the rotation after t steps,
    # write (laps, offset) = divmod(s + t + shift, period).
    # At f = first + offset its cost is laps*lap + prefix[f] - prefix[s] + bias.
    prefix = list(accumulate(cost, initial=0))
    routes = []
    for last, dest in enumerate(nxt):
        if dest > last:
            continue
        lo, end = len(routes), last + 1
        if dest == lo:
            route = (lo, end - lo, prefix[end] - prefix[lo], -lo, 0)
        else:
            # Leaving this run costs prefix[end]-prefix[s]. Continue at
            # dest with t-(end-s) steps using its already known route.
            first, period, lap, shift, bias = routes[dest]
            route = (first, period, lap, shift + dest - end,
                     bias + prefix[end] - prefix[dest])
        routes.extend([route] * (end - lo))
    return prefix, routes


def solve(nxt, cost, queries):
    """Return the next card and drift in milliseconds for each request."""
    if not queries:
        return ()
    if len(nxt) == 1:
        charge = cost[0]
        return tuple((0, steps * charge) for _, steps in queries)

    # A sparse request needs at most nine lead-in steps and one local
    # rotation of at most 120 cards. Avoid indexing unrelated venues.
    sparse = len(queries) <= 2 or 64 * len(queries) < len(nxt)
    routes = None
    answers = []
    append = answers.append
    for start, steps in queries:
        if steps == 0:
            append((start, 0))
        elif steps == 1:
            append((nxt[start], cost[start]))
        elif steps < 9 or (sparse and steps < 18):
            pos, total = start, 0
            for _ in range(steps):
                total += cost[pos]
                pos = nxt[pos]
            append((pos, total))
        elif sparse:
            pos, total = start, 0
            for _ in range(9):
                total += cost[pos]
                pos = nxt[pos]
            last = pos
            while nxt[last] > last:
                last = nxt[last]
            first = nxt[last]
            end = last + 1
            laps, offset = divmod(pos - first + steps - 9, end - first)
            final = first + offset
            if laps:
                total += laps * sum(cost[first:end])
            if final >= pos:
                total += sum(cost[pos:final])
            else:
                total -= sum(cost[final:pos])
            append((final, total))
        else:
            if routes is None:
                prefix, routes = _index(nxt, cost)
            first, period, lap, shift, bias = routes[start]
            laps, offset = divmod(start + steps + shift, period)
            final = first + offset
            append((final, laps * lap + prefix[final] - prefix[start] + bias))
    return tuple(answers)
