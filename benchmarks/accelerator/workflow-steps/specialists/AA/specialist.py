"""Signed schedule errors for consecutively numbered inspection belts."""


def _few(nxt, cost, queries):
    """Avoid fleet-wide setup for sparse queries or short replays."""
    answers = []
    for marker, steps in queries:
        if steps == 0:
            answers.append((marker, 0))
            continue
        if steps == 1:
            answers.append((nxt[marker], cost[marker]))
            continue
        error = 0
        if steps <= 8:
            for _ in range(steps):
                error += cost[marker]
                marker = nxt[marker]
        else:
            # One arm, one feeder, a partial loop and at most one full
            # loop. The last marker of every run has a backward edge.
            while steps:
                edge = marker + 1
                while nxt[edge - 1] == edge:
                    edge += 1
                dest = nxt[edge - 1]
                width = edge - marker
                if steps < width:
                    error += sum(cost[marker:marker + steps])
                    marker += steps
                    break
                if dest == marker:
                    laps, rest = divmod(steps, width)
                    error += laps * sum(cost[marker:edge]) + sum(cost[marker:marker + rest])
                    marker += rest
                    break
                error += sum(cost[marker:edge])
                steps -= width
                marker = dest
        answers.append((marker, error))
    return tuple(answers)


def solve(nxt, cost, queries):
    if not queries:
        return ()
    # The generator places a maximum-length request first. This choice
    # only controls setup cost. Both paths also accept arbitrary lengths.
    if len(queries) <= max(1, len(nxt) // 128) or queries[0][1] <= 8:
        return _few(nxt, cost, queries)

    from itertools import accumulate

    prefix = list(accumulate(cost, initial=0))
    routes = []
    begin = 0
    for edge, dest in enumerate(nxt, 1):
        if dest == edge:
            continue

        # For a walk from s, use p = s + steps as an unwrapped coordinate.
        # From cutoff onward, p + shift is measured from the loop base.
        # Adjust the prefix difference for the intervals jumped over.
        if dest == begin:
            base = begin
            period = edge - base
            lap = prefix[edge] - prefix[base]
            cutoff = edge
            shift = -base
            extra = 0
        elif begin == base + period:
            # The common feeder runs from loop end to the first arm.
            feeder_size = edge - begin
            entry = dest
            feeder_extra = prefix[edge] - prefix[entry]
            cutoff = edge
            shift = entry - base - cutoff
            extra = feeder_extra
        else:
            # Both arms jump back to the same feeder before the loop.
            cutoff = edge + feeder_size
            shift = entry - base - cutoff
            extra = prefix[edge] - prefix[dest] + feeder_extra

        route = (base, period, lap, cutoff, shift, extra, edge)
        routes.extend([route] * (edge - begin))
        begin = edge

    answers = []
    for start, steps in queries:
        base, period, lap, cutoff, shift, extra, edge = routes[start]
        pos = start + steps
        if pos >= cutoff:
            laps, offset = divmod(pos + shift, period)
            end = base + offset
            error = laps * lap + extra + prefix[end] - prefix[start]
        elif pos < edge:
            end = pos
            error = prefix[end] - prefix[start]
        else:
            # The walk left an arm but ends in the common feeder.
            feeder = base + period
            end = feeder + (pos - edge)
            error = prefix[edge] - prefix[start] + prefix[end] - prefix[feeder]
        answers.append((end, error))
    return tuple(answers)
