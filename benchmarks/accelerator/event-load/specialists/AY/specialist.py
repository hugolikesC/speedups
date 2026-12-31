"""Duration of each panel count in a temporary-fencing rental ledger."""


def _separate(horizon, events):
    """Count disjoint rentals directly or decline on a possible overlap."""
    claimed = set()
    claim = claimed.add
    days = {}
    get = days.get
    idle = horizon
    left, right, rate = 0, -1, 0

    for start, stop, panels in events:
        length = stop - start
        if not length:
            continue
        if stop <= right and start >= left:
            # A weekend extension or partial collection is contained in
            # its preceding rental. Reassign just these days to the new rate.
            days[rate] -= length
            adjusted = rate + panels
            days[adjusted] = get(adjusted, 0) + length
            right = -1  # only one adjustment per independently charged group
            continue

        # A rental lasts at most twelve weeks. The two endpoint blocks
        # therefore cover every occupied day, including across a boundary.
        first = start >> 7
        if first in claimed:
            return None
        claim(first)
        last = (stop - 1) >> 7
        if last != first:
            if last != first + 1 or last in claimed:
                return None
            claim(last)

        idle -= length
        days[panels] = get(panels, 0) + length
        left, right, rate = start, stop, panels

    if idle:
        days[0] = get(0, 0) + idle
    return tuple(sorted((load, length) for load, length in days.items() if length))


def _overlapping(horizon, events):
    """Combine changes at identical dates, including early collections."""
    if horizon <= 4096 and horizon <= len(events):
        # Only short, busy reports use an indexed table of date changes.
        changes = [0] * (horizon + 1)
        for start, stop, panels in events:
            changes[start] += panels
            changes[stop] -= panels
        dates = range(horizon + 1)
    else:
        changes = {}
        old = changes.get
        for start, stop, panels in events:
            changes[start] = old(start, 0) + panels
            changes[stop] = old(stop, 0) - panels
        dates = sorted(changes)

    days = {}
    get = days.get
    level = previous = 0
    for date in dates:
        change = changes[date]
        if change:
            if date != previous:
                days[level] = get(level, 0) + (date - previous)
            level += change
            previous = date
    if previous < horizon:
        days[level] = get(level, 0) + (horizon - previous)
    return tuple(sorted(days.items()))


def solve(horizon, events):
    """Return a sorted histogram of panel counts including any idle days."""
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    if len(events) == 1:
        start, stop, panels = events[0]
        duration = stop - start
        if not panels or not duration:
            return ((0, horizon),)
        if duration == horizon:
            return ((panels, duration),)
        idle = (0, horizon - duration)
        hired = (panels, duration)
        return (idle, hired) if panels > 0 else (hired, idle)
    # Even perfect pairing needs at least one separate block per two rows.
    if (horizon + 127) // 128 >= (len(events) + 1) // 2:
        answer = _separate(horizon, events)
        if answer is not None:
            return answer
    return _overlapping(horizon, events)
