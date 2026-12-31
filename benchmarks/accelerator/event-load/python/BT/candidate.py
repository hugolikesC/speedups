"""Exact load durations from a sweep over signed changes."""


def _disjoint(events):
    """Certify a monotone list of disjoint intervals in either direction."""
    if events[0][0] > events[-1][0]:
        events = reversed(events)
    previous = 0
    for start, stop, _ in events:
        if start < previous:
            return False
        previous = stop
    return True


def solve(horizon, events):
    if not horizon:
        return ()
    count = len(events)
    if not count:
        return ((0, horizon),)
    if count == 1:
        start, stop, load = events[0]
        width = stop - start
        if not width or not load:
            return ((0, horizon),)
        if width == horizon:
            return ((load, width),)
        idle = (0, horizon - width)
        used = (load, width)
        return (used, idle) if load < 0 else (idle, used)

    # The low part can hold the entire horizon without carrying. Zero
    # represents an empty slot because only positive spans are recorded.
    bits = horizon.bit_length()
    mask = (1 << bits) - 1
    slots = min(4093, 2 * count + 1)
    partial = [0] * slots
    spilled = []

    def record(level, length):
        index = level % slots
        old = partial[index]
        if old >> bits == level:
            partial[index] = old + length
        else:
            if old:
                spilled.append(old)
            partial[index] = (level << bits) + length

    level = 0
    if _disjoint(events):
        # The widths are additive. Charge all gaps to zero just once.
        idle = horizon
        for start, stop, load in events:
            if load and start != stop:
                length = stop - start
                record(load, length)
                idle -= length
    elif horizon <= 2 * count:
        # Coalesce coincident boundaries in a bounded difference array.
        changes = [0] * (horizon + 1)
        for start, stop, load in events:
            changes[start] += load
            changes[stop] -= load
        previous = 0
        for time, delta in enumerate(changes):
            if delta:
                if time != previous:
                    record(level, time - previous)
                    previous = time
                level += delta
        idle = horizon - previous
        del changes
    else:
        # Endpoint deltas in [-10**6, 10**6] need 21 bits after biasing.
        # Sorting the integer tags puts every change at a time together.
        tags = []
        append = tags.append
        for start, stop, load in events:
            if load and start != stop:
                append((start << 21) + (1_000_000 + load))
                append((stop << 21) + (1_000_000 - load))
        tags.sort()
        previous = 0
        for tag in tags:
            time = tag >> 21
            if time != previous:
                record(level, time - previous)
                previous = time
            level += (tag & 2_097_151) - 1_000_000
        idle = horizon - previous
        del append, tags

    # Both endpoints of each interval were included, so any trailing
    # span in either sweep is idle.
    if idle:
        record(0, idle)

    # With no eviction each load has a unique slot. Even adversarial
    # collisions only add one partial total per positive span to the sort.
    if not spilled:
        return tuple((tag >> bits, tag & mask) for tag in sorted(filter(None, partial)))
    spilled.extend(filter(None, partial))
    spilled.sort()
    answer = []
    last = spilled[0] >> bits
    total = 0
    for tag in spilled:
        key = tag >> bits
        if key != last:
            answer.append((last, total))
            last = key
            total = 0
        total += tag & mask
    answer.append((last, total))
    return tuple(answer)
