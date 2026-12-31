"""Exact occupancy durations for overnight storage manifests."""


def _deposits(horizon, events):
    # There are only 24 deposit slots. Before the first possible early
    # pickup, cancellations can only reduce the matching deposit.
    amounts = [0] * 24
    for start, end, bins in events:
        if start >= 24 or end != horizon:
            return None
        amounts[start] += bins
    answer = []
    last = active = 0
    for point, added in enumerate(amounts):
        if added < 0:
            return None
        if added:
            if point > last:
                answer.append((active, point - last))
            active += added
            last = point
    if last < horizon:
        answer.append((active, horizon - last))
    return tuple(answer)


def _single(horizon, events):
    # A clipped pickup cannot affect any observed slot. Keep the final
    # boundary so a nonempty last span is still charged.
    changes = {horizon: 0}
    get = changes.get
    for start, end, bins in events:
        changes[start] = get(start, 0) + bins
        if end < horizon:
            changes[end] = get(end, 0) - bins
    return (changes,)


def _calendars(horizon, events):
    # Four weeks per block. Even a deferred pickup ends within 170 slots
    # of deposit, so no booking can cross two block boundaries.
    width = 28 * 96
    if horizon <= width:
        return _single(horizon, events)

    blocks = {}
    left = right = 0
    for start, end, bins in events:
        # A manifest's bookings usually arrive in the same block.
        if start >= right or start < left:
            number = start // width
            left = number * width
            right = left + width
            changes = blocks.get(number)
            if changes is None:
                changes = blocks[number] = {}
            get = changes.get
        changes[start] = get(start, 0) + bins
        if end <= right:
            changes[end] = get(end, 0) - bins
        elif end <= right + width:
            # End the first piece at the boundary and restart there.
            changes[right] = get(right, 0) - bins
            tail = blocks.setdefault(number + 1, {})
            tail[right] = tail.get(right, 0) + bins
            tail[end] = tail.get(end, 0) - bins
        else:
            # Also accept longer intervals from outside the overnight model.
            return _single(horizon, events)
    return blocks.values()


def solve(horizon, events):
    """Sum nonempty spans in any block order, then recover idle duration."""
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    if horizon <= 56 - 8:
        answer = _deposits(horizon, events)
        if answer is not None:
            return answer

    durations = {}
    get = durations.get
    for changes in _calendars(horizon, events):
        last = active = 0
        for point in sorted(changes):
            if active:
                durations[active] = get(active, 0) + (point - last)
            active += changes[point]
            last = point

    idle = horizon - sum(durations.values())
    if idle:
        durations[0] = idle
    return tuple(sorted(durations.items()))
