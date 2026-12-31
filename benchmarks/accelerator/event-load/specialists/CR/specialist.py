"""Exact time at each reserved wattage on the laundry booking grid."""


_SLOTS = 7 * 24 * 12


def solve(horizon, events):
    """Count load durations for endpoints exported from the five-minute week."""
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)

    # For a fine export, different week slots are separated by at least
    # floor(horizon / _SLOTS). Pick a power of two no larger than this.
    shift = max(0, (horizon // _SLOTS).bit_length() - 1)
    size = (horizon >> shift) + 1
    if len(events) * 8 < size:
        # A handful of bookings can be cheaper to order on their own.
        changes = {}
        get = changes.get
        for start, stop, watts in events:
            changes[start] = get(start, 0) + watts
            changes[stop] = get(stop, 0) - watts
        edges = sorted(changes.items())
    elif shift:
        changes = [0] * size
        ticks = [0] * size
        for start, stop, watts in events:
            i = start >> shift
            j = stop >> shift
            changes[i] += watts
            changes[j] -= watts
            ticks[i] = start
            ticks[j] = stop
        edges = zip(ticks, changes)
    else:
        changes = [0] * size
        for start, stop, watts in events:
            changes[start] += watts
            changes[stop] -= watts
        edges = enumerate(changes)

    durations = {}
    previous = power = 0
    for tick, delta in edges:
        if delta:
            if tick > previous:
                durations[power] = durations.get(power, 0) + (tick - previous)
            power += delta
            previous = tick
    if previous < horizon:
        durations[power] = durations.get(power, 0) + (horizon - previous)
    return tuple(sorted(durations.items()))
