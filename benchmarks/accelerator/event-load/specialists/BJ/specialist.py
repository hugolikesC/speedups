"""Exact duration at each net power across equipment and charger phases."""

from operator import itemgetter


def _boundaries(horizon, events):
    # Each original triple already holds its start in field zero and
    # its power in field two. Keep the stop pending for the next phase.
    edges = []
    stop = horizon
    previous = 0
    for event in events:
        start, end, watts = event
        if start == stop:
            # In particular, a fast charge handing off to half power
            # produces one upward step at the switch.
            edges.append((start, 0, watts - previous))
        else:
            if stop < horizon:
                edges.append((stop, 0, -previous))
            edges.append(event)
        stop = end
        previous = watts
    if stop < horizon:
        edges.append((stop, 0, -previous))
    edges.sort(key=itemgetter(0))
    return edges


def solve(horizon, events):
    """Return ordered (watts, ticks) pairs for a half-open shift."""
    if not horizon:
        return ()
    n = len(events)
    if n == 0:
        return ((0, horizon),)
    if n == 1:
        start, end, watts = events[0]
        span = end - start
        if not span or not watts:
            return ((0, horizon),)
        if span == horizon:
            return ((watts, span),)
        active, idle = (watts, span), (0, horizon - span)
        return (active, idle) if watts < 0 else (idle, active)
    if horizon == 1:
        return ((sum(w for a, b, w in events if a < b), 1),)

    totals = {}
    get = totals.get
    # A single pack often supplies the entire request. Check the order
    # explicitly since a returned overnight pack can precede a new issue.
    if (n <= 3 and events[0][1] <= events[1][0]
            and (n < 3 or events[1][1] <= events[2][0])):
        idle = horizon
        for start, end, watts in events:
            if watts and end > start:
                span = end - start
                idle -= span
                totals[watts] = get(watts, 0) + span
        if idle:
            totals[0] = idle
        return tuple(sorted(totals.items()))

    prev = level = 0
    # Coarse resolutions cause many packs to switch at the same instant.
    # Limit the change table by both the event count and an absolute cap.
    if horizon <= 4 * n and horizon <= 65_536:
        changes = [0] * (horizon + 1)
        for start, end, watts in events:
            changes[start] += watts
            changes[end] -= watts
        for stamp, change in enumerate(changes):
            if change:
                if stamp != prev:
                    totals[level] = get(level, 0) + (stamp - prev)
                    prev = stamp
                level += change
    else:
        for stamp, _, change in _boundaries(horizon, events):
            if stamp != prev:
                totals[level] = get(level, 0) + (stamp - prev)
                prev = stamp
            level += change
    # The last load can be nonzero when the shift truncates a phase.
    if prev < horizon:
        totals[level] = get(level, 0) + (horizon - prev)
    return tuple(sorted(totals.items(), key=itemgetter(0)))
