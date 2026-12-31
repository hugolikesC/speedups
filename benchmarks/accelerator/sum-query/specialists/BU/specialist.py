"""First-use control for the platform changeover comprehension."""


def solve(data):
    turns = data["changeovers"]
    profiles = data["manifests"]
    coaches = data["carriages"]
    releases = data["releases"]
    if not turns or not profiles or not coaches or not releases:
        return 0

    # Each manifest occurrence sees every carriage sharing its reference.
    riders = {}
    for ref, _, seated, standing in coaches:
        riders[ref] = riders.get(ref, 0) + seated + standing
    loads = {}
    for ref, family, _, weight in profiles:
        loads[family] = loads.get(family, 0) + weight * riders.get(ref, 0)

    # A turn at buffer t contributes slope * d + intercept only for d > t.
    # Each event holds changes in these coefficients and a release weight.
    events = {}
    for reset, family, buffer, runs in turns:
        slope = loads.get(family, 0) * runs
        if not slope:
            continue
        event = events.get(buffer)
        if event is None:
            events[buffer] = [slope, slope * (reset - buffer), 0]
        else:
            event[0] += slope
            event[1] += slope * (reset - buffer)

    if not events:
        return 0
    if len(events) == 1:
        limit, (a, b, _) = next(iter(events.items()))
        return sum(weight * (a * delay + b)
                   for _, _, delay, weight in releases if delay > limit)

    first = min(events)
    for _, _, delay, weight in releases:
        if delay <= first:
            continue
        event = events.get(delay)
        if event is None:
            events[delay] = [0, 0, weight]
        else:
            event[2] += weight

    a = b = total = 0
    for time in sorted(events):
        slope, intercept, weight = events[time]
        # Read the old coefficients before admitting turns at this exact time.
        total += weight * (a * time + b)
        a += slope
        b += intercept
    return total
