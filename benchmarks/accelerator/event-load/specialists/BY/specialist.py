"""Exact flow durations on a resampled twelve-hour controller schedule."""

from collections import Counter
from itertools import accumulate, compress


_SECONDS = 12 * 60 * 60


def _durations(horizon, ordered):
    """Charge each gap to the flow after the previous boundary."""
    durations = {}
    get = durations.get
    last = level = 0
    for time, change in ordered:
        if not change:
            continue
        if time != last:
            durations[level] = get(level, 0) + (time - last)
            last = time
        level += change
    if last < horizon:
        durations[level] = get(level, 0) + (horizon - last)
    return tuple(sorted(durations.items()))


def _sparse(horizon, events):
    # Defer one end while inspecting the next record. A matching early
    # closure cancels the old end and moves the subtraction to its start.
    changes = {}
    get = changes.get
    pending = previous = 0
    for start, stop, flow in events:
        if start == stop:
            continue
        if flow < 0 and stop == pending and flow == -previous:
            pending = start
            continue
        if start == pending:
            changes[start] = get(start, 0) + (flow - previous)
        else:
            changes[pending] = get(pending, 0) - previous
            changes[start] = get(start, 0) + flow
        pending, previous = stop, flow
    changes[pending] = get(pending, 0) - previous
    order = sorted(changes)
    return _durations(horizon, zip(order, map(changes.__getitem__, order)))


def _slots(horizon, events, shift):
    # Distinct controller seconds have endpoints at least 2**shift ticks
    # apart. Keep the actual ticks because rounding makes gaps uneven.
    size = (horizon >> shift) + 1
    times = [None] * size
    changes = [0] * size
    for start, stop, flow in events:
        i = start >> shift
        if times[i] != start:
            if times[i] is not None:
                return _sparse(horizon, events)
            times[i] = start
        changes[i] += flow

        j = stop >> shift
        if times[j] != stop:
            if times[j] is not None:
                return _sparse(horizon, events)
            times[j] = stop
        changes[j] -= flow

    # Both iterators select exactly the slots with nonzero net change.
    return _durations(horizon, zip(compress(times, changes), filter(None, changes)))


def solve(horizon, events):
    """Return one positive duration per observed net flow, in flow order."""
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    if len(events) == 1:
        start, stop, flow = events[0]
        duration = stop - start
        if not duration or not flow:
            return ((0, horizon),)
        if duration == horizon:
            return ((flow, horizon),)
        idle = (0, horizon - duration)
        active = (flow, duration)
        return (idle, active) if flow > 0 else (active, idle)
    limit = 4 * len(events)
    if horizon < 2 * _SECONDS and horizon <= limit:
        # All slots are single ticks on a short, densely sampled grid.
        changes = [0] * (horizon + 1)
        for start, stop, flow in events:
            if start != stop:
                changes[start] += flow
                changes[stop] -= flow
        changes.pop()
        return tuple(sorted(Counter(accumulate(changes)).items()))

    shift = (horizon // _SECONDS).bit_length() - 1
    if shift > 0 and (horizon >> shift) <= limit:
        return _slots(horizon, events, shift)
    return _sparse(horizon, events)
