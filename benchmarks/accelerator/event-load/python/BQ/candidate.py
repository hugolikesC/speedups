"""Exact load durations for one batch of signed half-open intervals."""

from operator import itemgetter


def _sparse(horizon, events):
    starts = sorted(events, key=itemgetter(0))
    # Finalize isolated intervals before paying for the second sort.
    covered = 0
    n = len(starts)
    for i, (start, end, weight) in enumerate(starts):
        if not weight or start == end:
            continue
        if i + 1 < n and end > starts[i + 1][0]:
            break
        covered += end - start
        yield weight, end - start
    else:
        if covered < horizon:
            yield 0, horizon - covered
        return

    # No charged prefix interval extends past the first remaining start.
    if i:
        del starts[:i]
    last = starts[0][0]
    if last > covered:
        yield 0, last - covered

    ends = sorted(starts, key=itemgetter(1))
    # The extra start is later than every possible end, including horizon.
    starts.append((horizon + 1, 0, 0))
    pending = iter(starts)
    start, _, amount = next(pending)
    load = 0
    for _, end, weight in ends:
        while start <= end:
            if start != last:
                yield load, start - last
                last = start
            load += amount
            start, _, amount = next(pending)
        if end != last:
            yield load, end - last
            last = end
        load -= weight
    if last < horizon:
        yield load, horizon - last


def _dense(horizon, events):
    changes = [0] * (horizon + 1)
    for start, end, amount in events:
        changes[start] += amount
        changes[end] -= amount
    load = last = 0
    for point, delta in enumerate(changes):
        if delta:
            if point != last:
                yield load, point - last
                last = point
            load += delta
    if last < horizon:
        yield load, horizon - last


def solve(horizon, events):
    """Return the total occupied duration at each load in increasing order."""
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n == 1:
        a, b, load = events[0]
        length = b - a
        if not load or not length:
            return ((0, horizon),)
        if length == horizon:
            return ((load, length),)
        idle = (0, horizon - length)
        busy = (load, length)
        return (busy, idle) if load < 0 else (idle, busy)

    spans = _dense(horizon, events) if horizon <= 2 * n else _sparse(horizon, events)

    # One direct lookup per span. Save a displaced total instead of probing
    # through a collision chain. Each saved pair covers disjoint time.
    size = min(n, horizon, 4093) | 1
    keys = [0] * size
    lengths = [0] * size
    displaced = []
    for load, duration in spans:
        slot = load % size
        if keys[slot] == load:
            lengths[slot] += duration
        else:
            if lengths[slot]:
                displaced.append((keys[slot], lengths[slot]))
            keys[slot] = load
            lengths[slot] = duration

    survivors = [(k, v) for k, v in zip(keys, lengths) if v]
    if not displaced:
        survivors.sort()
        return tuple(survivors)

    # Repeated evictions of the same key can only add to the sort input.
    displaced.extend(survivors)
    displaced.sort(key=itemgetter(0))
    # Reuse the existing pair for singleton runs of a load.
    pairs = iter(displaced)
    current = next(pairs)
    answer = []
    for pair in pairs:
        if pair[0] == current[0]:
            current = (pair[0], current[1] + pair[1])
        else:
            answer.append(current)
            current = pair
    answer.append(current)
    return tuple(answer)
