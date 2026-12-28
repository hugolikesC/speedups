"""Local arrival labels for a weekly timetable of travel legs."""

from functools import cache


_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
# Terminal clock offsets from UTC, measured in quarter hours.
_OFFSETS = (-48, -32, -20, -14, -12, 0, 4, 8, 16, 22, 23, 32, 36, 38, 48, 56)


def label():
    return "Local arrival times on weekly itineraries"


def unique(seed, n):
    legs = []
    for i in range(n):
        # The step is coprime to 10080, so departure minutes cannot
        # repeat within the requested portion of a week.
        route, departure = divmod(10081 * seed + 100000007 * i, 10080)
        rest, start = divmod(route, 16)
        extra, end = divmod(rest, 16)
        origin, destination = _OFFSETS[start], _OFFSETS[end]
        # Longer trips for more widely separated clocks, allowing for
        # routes across the date line and variation in connection time.
        gap = abs(destination - origin) % 96
        duration = 45 + 20 * min(gap, 96 - gap) + extra % 512
        legs.append((departure << 25) | (duration << 14)
                    | ((origin + 48) << 7) | (destination + 48))
    return tuple(legs)


def convert(item):
    departure = item >> 25
    duration = (item >> 14) & 2047
    origin = ((item >> 7) & 127) - 48
    destination = (item & 127) - 48
    arrival = departure + duration + 15 * (destination - origin)
    day, minute_of_day = divmod(arrival, 1440)
    hour, minute = divmod(minute_of_day, 60)
    return f"{_DAYS[day % 7]} {hour:02d}:{minute:02d}"


def fast(items):
    n = len(items)
    if n > 1 and items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n
    if n < 16:
        return tuple(map(convert, items))

    # Inspect both nearby and dispersed legs before paying for memoization.
    probe = items[:16] + items[16::max(1, (n - 16) // 48)]
    distinct = len(set(probe))
    if n < 128 or 2 * distinct <= len(probe):
        render = convert
    else:
        digits = tuple(f"{i:02d}" for i in range(60))
        hours = digits[:24]
        prefixes = tuple(f"{day} {hour}:" for day in _DAYS for hour in hours)

        def render(item):
            shift = (item & 127) - ((item >> 7) & 127)
            arrival = (item >> 25) + ((item >> 14) & 2047) + 15 * shift
            hour, minute = divmod(arrival, 60)
            return prefixes[hour % 168] + digits[minute]

    if distinct < len(probe):
        render = cache(render)
    return tuple(map(render, items))
