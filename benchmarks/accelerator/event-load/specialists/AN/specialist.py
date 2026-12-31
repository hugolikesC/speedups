"""Wagon-minute differences from a timetable with bounded arrival disorder."""

from bisect import bisect_left


_BLOCK = 4096
# Relative to arrival, planned readiness is 28..75 and actual readiness
# is 3..264. Rounding readiness minus 18 up to a slot adds at most 179.
# A further slot adds up to 180, and the actual call shifts by -9..18.
# Both endpoints therefore lie in [-24, 623] relative to arrival.
# At most seven groups share an arrival. Twenty-four later arrivals are
# at least 648 minutes later, beyond the 647-minute endpoint envelope.
_SEPARATION = 24 * 7


def _short(horizon, events):
    # Only used for at most one block of boundaries and at most n ticks.
    changes = [0] * (horizon + 1)
    for a, b, wagons in events:
        if a != b:
            changes[a] += wagons
            changes[b] -= wagons
    totals = {}
    previous = load = 0
    for tick, delta in enumerate(changes):
        if delta:
            if tick:
                totals[load] = totals.get(load, 0) + (tick - previous)
            previous = tick
            load += delta
    if previous < horizon:
        totals[0] = totals.get(0, 0) + (horizon - previous)
    return tuple(sorted(totals.items()))


def _sweep(horizon, events, block):
    n = len(events)
    pending = {}
    totals = {}
    duration = totals.get
    previous = load = 0
    for start in range(0, n, block):
        end = start + block
        changes = pending
        lookup = changes.get
        for a, b, wagons in events[start:end]:
            if a != b:
                changes[a] = lookup(a, 0) + wagons
                changes[b] = lookup(b, 0) - wagons

        ticks = sorted(changes)
        if ticks and ticks[0] < previous:
            # An externally reordered stream broke the timetable bound.
            return None
        if end < n:
            # No unseen group can start before this earlier group's stop.
            # Hold back equality because time scaling can collapse endpoints.
            # Even older records, another 168 places back, can contribute
            # at most one held timestamp because they end by the cutoff.
            cutoff = events[end - _SEPARATION][1]
            first = bisect_left(ticks, cutoff)
            pending = {t: changes[t] for t in ticks[first:]}
            del ticks[first:]

        for tick in ticks:
            delta = changes[tick]
            if delta:
                if tick > previous:
                    totals[load] = duration(load, 0) + (tick - previous)
                previous = tick
                load += delta

    if previous < horizon:
        totals[0] = duration(0, 0) + (horizon - previous)
    return tuple(sorted(totals.items()))


def solve(horizon, events):
    """Return every observed signed wagon difference and its duration."""
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    if horizon <= _BLOCK and horizon <= len(events):
        return _short(horizon, events)
    answer = _sweep(horizon, events, _BLOCK)
    if answer is None:
        return _sweep(horizon, events, len(events))
    return answer
