"""Duration at each combined hourly crane hire rate."""

from operator import itemgetter


def solve(horizon, events):
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)

    if horizon <= 2 * len(events):
        # Shift starts and stops cluster at a few hours on crowded calendars.
        # Combine them before sorting. No entry is needed for an unused hour.
        changes = {}
        previous = changes.get
        for start, end, rate in events:
            changes[start] = previous(start, 0) + rate
            changes[end] = previous(end, 0) - rate
        points = sorted(changes.items(), key=itemgetter(0))
    else:
        points = []
        add = points.append
        for start, end, rate in events:
            # The previous hire's end change and the credit's end change
            # cancel. Move that change to the effective return instead.
            if rate < 0 and points and points[-1] == (end, rate):
                points[-1] = (start, rate)
            else:
                add((start, rate))
                add((end, -rate))
        points.sort(key=itemgetter(0))

    durations = {}
    elapsed = durations.get
    last = load = 0
    for hour, change in points:
        if hour != last:
            durations[load] = elapsed(load, 0) + (hour - last)
            last = hour
        load += change
    if last < horizon:
        durations[0] = elapsed(0, 0) + (horizon - last)
    return tuple(sorted(durations.items()))
