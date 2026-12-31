"""Exact load durations from half-open intervals."""

from operator import itemgetter


def _overlap(starts, index, limit):
    # The closing marker guarantees a start at or beyond limit. Neutral
    # rows passed here cannot lie inside a later, disjoint interval too.
    while True:
        a, b, load = starts[index]
        if a >= limit:
            return False
        if load and a < b:
            return True
        index += 1


def _finish(hist, batches):
    if not batches:
        return tuple(sorted(hist.items()))
    # A level can appear in several batches. Merge equal levels after sorting.
    batches.extend(hist.items())
    batches.sort(key=itemgetter(0))
    records = iter(batches)
    current, total = next(records)
    answer = []
    for level, duration in records:
        if level == current:
            total += duration
        else:
            answer.append((current, total))
            current, total = level, duration
    answer.append((current, total))
    return tuple(answer)


def solve(horizon, events):
    """Return increasing (net load, positive tick count) pairs."""
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    if len(events) == 1:
        a, b, load = events[0]
        if not load or a == b:
            return ((0, horizon),)
        span = (load, b - a)
        if b - a == horizon:
            return (span,)
        idle = (0, horizon - (b - a))
        return (idle, span) if load > 0 else (span, idle)

    # Python's adaptive sort exploits existing runs. A final marker closes
    # the sweep at horizon and keeps one end strictly beyond all starts.
    starts = sorted(events, key=itemgetter(0))
    starts.append((horizon, horizon + 1, 0))
    hist = {}
    batches = []
    batch_size = 4096
    idle = horizon
    for i, (a, b, load) in enumerate(starts):
        if not load or a == b:
            continue
        if b > starts[i + 1][0] and _overlap(starts, i + 1, b):
            # No earlier counted interval extends past a. Reserve the
            # entire suffix for the sweep, including any idle spans there.
            idle -= horizon - a
            del starts[:i]
            break
        duration = b - a
        idle -= duration
        hist[load] = hist.get(load, 0) + duration
        if len(hist) == batch_size:
            batches.extend(hist.items())
            hist.clear()
    else:
        if idle:
            hist[0] = idle
        return _finish(hist, batches)

    # Sort references by end time, reusing the start order when possible.
    ends = iter(sorted(starts, key=itemgetter(1)))
    _, stop, leaving = next(ends)
    last = starts[0][0]
    level = 0
    for start, _, entering in starts:
        while stop <= start:
            if stop > last:
                hist[level] = hist.get(level, 0) + (stop - last)
                last = stop
                if len(hist) == batch_size:
                    batches.extend(hist.items())
                    hist.clear()
            level -= leaving
            _, stop, leaving = next(ends)
        if start > last:
            hist[level] = hist.get(level, 0) + (start - last)
            last = start
            if len(hist) == batch_size:
                batches.extend(hist.items())
                hist.clear()
        level += entering

    if idle:
        hist[0] = hist.get(0, 0) + idle
    return _finish(hist, batches)
