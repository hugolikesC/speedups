"""Elapsed travel time from two local clocks and their explicit UTC offsets."""

from functools import cache


_OFFSETS = (-660, -480, -420, -300, -210, -180, 0, 60,
            120, 330, 345, 480, 540, 570, 765, 840)


def label():
    return "Travel minutes across local dates and time zones"


def unique(seed, n):
    def clock(minutes):
        return f"{minutes // 60:02d}:{minutes % 60:02d}"

    def zone(offset):
        return ("-" if offset < 0 else "+") + clock(abs(offset))

    # An odd stride visits each pair of offsets and departure slot exactly
    # once before repeating in this power-of-two space.
    size = len(_OFFSETS) ** 2 * 64
    stride = 7919 + 2 * (seed // size)
    lines = []
    for i in range(n):
        code = (2053 * seed + stride * i) % size
        pair, slot = divmod(code, 64)
        a, b = divmod(pair, len(_OFFSETS))
        origin, destination = _OFFSETS[a], _OFFSETS[b]
        departure = 300 + 15 * slot + 5 * (seed % 3)

        # Synthetic journey lengths with time for a possible connection.
        gap = (destination - origin) % 1440
        connection = 5 * ((7 * slot + 13 * pair + seed // size) % 49)
        duration = 45 + min(gap, 1440 - gap) + connection
        day, arrival = divmod(departure - origin + duration + destination, 1440)
        lines.append(f"{clock(departure)} {zone(origin)} {day:+d} "
                     f"{clock(arrival)} {zone(destination)}")
    return tuple(lines)


def convert(item):
    start, origin, day, end, destination = item.split()
    departure = 60 * int(start[:2]) + int(start[3:])
    arrival = 60 * int(end[:2]) + int(end[3:])
    first = 60 * int(origin[1:3]) + int(origin[4:])
    last = 60 * int(destination[1:3]) + int(destination[4:])
    if origin[0] == "-":
        first = -first
    if destination[0] == "-":
        last = -last
    return 1440 * int(day) + (arrival - last) - (departure - first)


def fast(items):
    if len(items) < 5:
        return tuple(map(convert, items))

    @cache
    def minutes(token):
        if len(token) == 2:
            return int(token) * 1440
        amount = 60 * int(token[-5:-3]) + int(token[-2:])
        return -amount if token[0] == "-" else amount

    @cache
    def elapsed(item):
        start, origin, days, end, destination = map(minutes, item.split())
        return days + (end - destination) - (start - origin)

    return tuple(map(elapsed, items))
