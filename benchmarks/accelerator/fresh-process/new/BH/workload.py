"""Minute readings and historical reports from a home freezer monitor."""

from random import Random


def _log(rng, n, first_minute):
    # The thermostat senses the cabinet. A separate air probe also sees
    # the brief warm plume from an open door. Internal units are 0.01 C.
    cut_in = rng.randrange(-1760, -1640)
    cut_out = cut_in - rng.randrange(200, 321)
    leak = rng.randrange(4, 8)
    cooling = rng.randrange(18, 26)
    cabinet = rng.randrange(cut_out, cut_in + 1)
    running = bool(rng.randrange(2))
    plume = 0

    for i in range(n):
        hour = ((first_minute + i) % 1440) // 60
        meal = 6 <= hour < 9 or 17 <= hour < 20
        plume = plume * 3 // 4
        if rng.randrange(100 if meal else 900) == 0:
            rise = rng.randrange(120, 411)
            plume += rise
            cabinet += rise // 7

        start = -1
        if not running and cabinet >= cut_in:
            running = True
            start = i
        elif running and cabinet <= cut_out:
            running = False

        cabinet += leak + rng.randrange(-2, 3)
        if running:
            cabinet -= cooling
        air = cabinet + plume + rng.randrange(-5, 6)
        yield (air + 5) // 10, start


def _request(rng, n, first_minute, boundaries):
    report = rng.randrange(10)
    if report < 5:
        end = rng.randrange(1, n + 1)
        width = (15, 30, 60, 180)[rng.randrange(4)]
        return max(0, end - width), end
    if report < 8:
        cycle = rng.randrange(len(boundaries) - 1)
        return boundaries[cycle], boundaries[cycle + 1]

    # Choose a calendar day intersecting the recording, including partial days.
    days = (first_minute + n - 1) // 1440 + 1
    midnight = 1440 * rng.randrange(days) - first_minute
    return max(0, midnight), min(n, midnight + 1440)


def generate(seed, n, q):
    """Return air temperatures in tenths of a degree Celsius and report windows."""
    if n < 1 or q < 0:
        raise ValueError("Expected a positive reading count and nonnegative request count")
    rng = Random(seed)
    first_minute = rng.randrange(1440)
    log = tuple(_log(rng, n, first_minute))
    values = tuple(value for value, _ in log)
    boundaries = (0,) + tuple(start for _, start in log if start > 0) + (n,)
    requests = tuple(_request(rng, n, first_minute, boundaries) for _ in range(q))
    return values, requests
