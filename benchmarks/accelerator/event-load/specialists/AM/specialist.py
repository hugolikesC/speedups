"""Net credit rates for bookings confined to individual studio days."""

from collections import defaultdict


def _bill_day(day, rows, totals):
    count = len(rows)
    if count == 1:
        a, b, rate = rows[0]
        if a < b:
            totals[rate] += b - a
        return
    if count == 2:
        (a, b, rate), (c, d, adjustment) = rows
        # Cancellations, discounts, faults and guest charges all
        # occupy a subinterval of the reservation that precedes them.
        if a <= c < d <= b:
            totals[rate + adjustment] += d - c
            if a < c or d < b:
                totals[rate] += (c - a) + (b - d)
            return
        if b <= c or d <= a:
            if a < b:
                totals[rate] += b - a
            if c < d:
                totals[adjustment] += d - c
            return

    # There are 721 possible endpoints including closing time. A scan
    # visits at most four endpoints per posting plus one for closing.
    if 4 * count >= 720:
        base = day * 720
        changes = [0] * 721
        for a, b, rate in rows:
            changes[a - base] += rate
            changes[b - base] -= rate
        times = range(721)
    else:
        changes = {}
        get = changes.get
        for a, b, rate in rows:
            changes[a] = get(a, 0) + rate
            changes[b] = get(b, 0) - rate
        times = sorted(changes)

    previous = level = 0
    for time in times:
        change = changes[time]
        if change:
            if level:
                totals[level] += time - previous
            previous = time
            level += change


def solve(horizon, events):
    """Return the sorted histogram of open minutes at each net credit rate."""
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)

    totals = defaultdict(int)
    if horizon <= 720:
        _bill_day(0, events, totals)
    elif horizon <= 720 * len(events):
        groups = defaultdict(list)
        for event in events:
            groups[event[0] // 720].append(event)
        for day, rows in groups.items():
            _bill_day(day, rows, totals)
    else:
        # With more days than postings, keep a lone booking by reference.
        # Allocate a list only if a second posting lands on the same day.
        groups = {}
        get = groups.get
        for event in events:
            day = event[0] // 720
            first = get(day)
            if first is None:
                groups[day] = event
            elif type(first) is tuple:
                groups[day] = [first, event]
            else:
                first.append(event)
        for day, rows in groups.items():
            if type(rows) is tuple:
                a, b, rate = rows
                if a < b:
                    totals[rate] += b - a
            else:
                _bill_day(day, rows, totals)

    # All nonzero spans belong to exactly one day. The complement includes
    # both unbooked minutes and intervals with perfectly offsetting rates.
    totals.pop(0, None)
    idle = horizon - sum(totals.values())
    if idle:
        totals[0] = idle
    return tuple(sorted(totals.items()))
