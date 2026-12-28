"""A station board for a two-way rail line with changing headways."""

from math import gcd


# (Number of departures, seconds to the next departure), starting at 05:00.
_BANDS = ((12, 600), (36, 300), (36, 600), (36, 300), (18, 600), (8, 900))
_START = 18000
_RETURN_DELAY = 180
_DWELL = 25
# Running seconds between successive stations, excluding platform stops.
_LEGS = (
    110, 85, 125, 100, 140, 90, 115, 130, 80, 105,
    120, 95, 150, 100, 135, 85, 110, 115, 100, 160,
    95, 125, 105, 90, 135, 80, 105, 120, 110, 145, 95,
)


def label():
    return "Rail timetable board times by train and station"


def unique(seed, n):
    size = 64 * sum(count for count, gap in _BANDS)
    start = seed % size
    stride = 2 * ((31 * seed + seed // size) % (size // 2)) + 1
    while gcd(stride, size) != 1:
        stride += 2
    return tuple((start + i * stride) % size for i in range(n))


def convert(item):
    """Departure at the origin or arrival elsewhere, in service-day seconds."""
    train, platform = divmod(item, 64)
    reverse, station = divmod(platform, 32)
    departure = _START + reverse * _RETURN_DELAY
    for count, gap in _BANDS:
        if train < count:
            departure += train * gap
            break
        departure += count * gap
        train -= count

    legs = _LEGS[station:] if reverse else _LEGS[:station]
    return departure + sum(legs) + max(0, len(legs) - 1) * _DWELL


def fast(items):
    if not items:
        return ()
    first = items[0]
    if first == items[-1] and items.count(first) == len(items):
        return (convert(first),) * len(items)
    if len(items) < 12:
        return tuple(map(convert, items))

    departures = []
    start = _START
    for count, gap in _BANDS:
        end = start + count * gap
        departures.extend(range(start, end, gap))
        start = end

    # The first leg has no preceding dwell. Each later leg has one.
    offsets = [0] * 64
    offsets[63] = _RETURN_DELAY
    outward = -_DWELL
    inward = _RETURN_DELAY - _DWELL
    for step in range(1, 32):
        outward += _LEGS[step - 1] + _DWELL
        inward += _LEGS[-step] + _DWELL
        offsets[step] = outward
        offsets[63 - step] = inward

    return tuple(departures[item >> 6] + offsets[item & 63] for item in items)
