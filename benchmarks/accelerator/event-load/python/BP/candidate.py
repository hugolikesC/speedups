"""Exact load durations from half-open signed events."""

from itertools import chain
from operator import itemgetter


def _shape(events, starts_sorted=False):
    # With a <= b, an inversion of either endpoint implies a < last_b.
    last_a = last_b = 0
    overlap = False
    ends_in_order = True
    for a, b, _ in events:
        if a < last_b:
            if a < last_a:
                return None
            overlap = True
            if b < last_b:
                if starts_sorted:
                    # Both overlap and the need for a second order are
                    # settled. No later start can invalidate this decision.
                    return True, False
                ends_in_order = False
        last_a, last_b = a, b
    return overlap, ends_in_order


def _spans(horizon, events):
    if horizon <= 2 * len(events):
        changes = [0] * (horizon + 1)
        for a, b, weight in events:
            changes[a] += weight
            changes[b] -= weight
        last = level = 0
        for t, delta in enumerate(changes):
            if delta:
                if t > last:
                    yield level, t - last
                level += delta
                last = t
        if last < horizon:
            yield level, horizon - last
        return

    shape = _shape(events)
    if shape is None:
        events = sorted(events, key=itemgetter(0))
        shape = _shape(events, starts_sorted=True)
    overlap, ends_in_order = shape
    if not overlap:
        idle = horizon
        for a, b, weight in events:
            if weight and b > a:
                span = b - a
                idle -= span
                yield weight, span
        if idle:
            yield 0, idle
        return

    ends = iter(events if ends_in_order else sorted(events, key=itemgetter(1)))
    pending = next(ends)
    last = level = 0
    for start, _, weight in events:
        # Leave ties pending. This start's own end is at least start,
        # so next(ends) cannot exhaust the iterator inside this loop.
        while pending[1] < start:
            _, stop, outgoing = pending
            if stop > last:
                yield level, stop - last
                last = stop
            level -= outgoing
            pending = next(ends)
        if start > last:
            yield level, start - last
            last = start
        level += weight
    for _, stop, outgoing in chain((pending,), ends):
        if stop > last:
            yield level, stop - last
            last = stop
        level -= outgoing
    if last < horizon:
        yield 0, horizon - last


def solve(horizon, events):
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    if len(events) == 1:
        a, b, weight = events[0]
        width = b - a
        if not width or not weight:
            return ((0, horizon),)
        if width == horizon:
            return ((weight, width),)
        occupied, idle = (weight, width), (0, horizon - width)
        return (occupied, idle) if weight < 0 else (idle, occupied)

    spans = _spans(horizon, events)
    totals = {}
    get = totals.get
    for level, span in spans:
        totals[level] = get(level, 0) + span
        if len(totals) == 256:
            break
    else:
        return tuple(sorted(totals.items()))

    # Bound even a full hash collision chain. Sort the partial totals
    # with just the unconsumed spans, without replaying any events.
    rows = list(totals.items())
    rows.extend(spans)
    rows.sort(key=itemgetter(0))
    ordered = iter(rows)
    previous, total = next(ordered)
    result = []
    for level, span in ordered:
        if level == previous:
            total += span
        else:
            result.append((previous, total))
            previous, total = level, span
    result.append((previous, total))
    return tuple(result)
