"""Queue-size durations for a single line served by several ticket windows."""


def solve(horizon, events):
    if not horizon:
        return ()

    # Parties served within their arrival tick never enter the sampled line.
    waits = [row for row in events if row[0] < row[1]]
    if not waits:
        return ((0, horizon),)

    # Both coordinates are nondecreasing in the original queue order.
    # Sorting by both resolves ties introduced by time quantization.
    waits.sort()

    # At most five booths, 43 parties per booth plus at most four extra
    # parties in one performance. Each party has one to six people.
    limit = 6 * min(len(waits), 5 * 43 + 4)
    times = [0] * (limit + 1)

    arrivals = iter(waits)
    start, _, joining = next(arrivals)
    sentinel = (horizon, horizon, 0)
    previous = waiting = peak = 0
    for _, stop, leaving in waits:
        # Calls at t precede new arrivals at t. All callers who leave at
        # this boundary entered strictly earlier, including after rounding.
        while start < stop:
            times[waiting] += start - previous
            waiting += joining
            previous = start
            start, _, joining = next(arrivals, sentinel)
        times[waiting] += stop - previous
        if waiting > peak:
            peak = waiting
        waiting -= leaving
        previous = stop
    times[0] += horizon - previous
    return tuple((q, times[q]) for q in range(peak+1) if times[q])
