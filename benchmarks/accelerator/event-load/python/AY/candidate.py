"""Duration of each signed load on a half-open integer timeline."""

from operator import itemgetter


def _bucket_shift(horizon, events):
    """Choose a power-of-two width for large, dispersed, unordered batches."""
    size = len(events)
    if size < 4096:
        return 0
    # The caller has already excluded dense timelines. This leaves
    # roughly 512 to 2048 endpoints in each bucket under uniform input.
    shift = horizon.bit_length() - (size.bit_length() - 9)
    seen = 0
    prev_a = prev_b = -1
    up_a = down_a = up_b = down_b = 0
    stride = size // 32
    for i in range(0, size, stride):
        a, b, weight = events[i]
        if not weight or a == b:
            continue
        a >>= shift
        b >>= shift
        seen |= (1 << a) | (1 << b)
        up_a += a > prev_a
        down_a += a < prev_a
        up_b += b > prev_b
        down_b += b < prev_b
        prev_a, prev_b = a, b
    if seen.bit_count() >= 8 and min(up_a, down_a) + min(up_b, down_b) >= 10:
        return shift
    return 0


def _groups(horizon, events):
    """Yield time-ordered groups of signed changes with a closing boundary."""
    if horizon <= 2 * len(events):
        delta = [0] * (horizon + 1)
        for a, b, weight in events:
            delta[a] += weight
            delta[b] -= weight
        yield ((t, d) for t, d in enumerate(delta) if d)
    else:
        by_time = itemgetter(0)
        shift = _bucket_shift(horizon, events)
        if shift:
            blocks = [[] for _ in range((horizon >> shift) + 1)]
            for a, b, weight in events:
                if weight and a != b:
                    blocks[a >> shift].append((a, weight))
                    blocks[b >> shift].append((b, -weight))
            for block in blocks:
                if block:
                    block.sort(key=by_time)
                    yield block
                    block.clear()
        else:
            # Two separate runs preserve order in presorted starts and ends.
            points = [(a, v) for a, b, v in events if v and a != b]
            points += [(b, -v) for a, b, v in events if v and a != b]
            points.sort(key=by_time)
            yield points
    yield ((horizon, 0),)


def _combine(parts):
    """Merge partial durations by load in place after a bounded map flush."""
    parts.sort(key=itemgetter(0))
    level, length = parts[0]
    write = 0
    for i in range(1, len(parts)):
        current, duration = parts[i]
        if current == level:
            length += duration
        else:
            parts[write] = (level, length)
            write += 1
            level, length = current, duration
    parts[write] = (level, length)
    del parts[write + 1:]
    return tuple(parts)


def solve(horizon, events):
    """Return sorted (load, duration) pairs, including any idle time."""
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    if len(events) == 1:
        a, b, weight = events[0]
        if not weight or a == b:
            return ((0, horizon),)
        active = (weight, b - a)
        if b - a == horizon:
            return (active,)
        idle = (0, horizon - (b - a))
        return (active, idle) if weight < 0 else (idle, active)

    # Keeping only O(log n) keys also bounds worst-case dictionary probing.
    limit = 128 * len(events).bit_length()
    totals = {}
    get = totals.get
    parts = []
    previous = level = 0
    for group in _groups(horizon, events):
        for t, delta in group:
            if t != previous:
                totals[level] = get(level, 0) + (t - previous)
                previous = t
                if len(totals) >= limit:
                    parts.extend(totals.items())
                    totals.clear()
            level += delta
    if not parts:
        return tuple(sorted(totals.items()))
    parts.extend(totals.items())
    return _combine(parts)
