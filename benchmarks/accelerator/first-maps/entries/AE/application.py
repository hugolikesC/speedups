"""Index a recurring local boarding timetable from departure timestamps."""

from functools import cache


_LOCAL_OFFSET = 19_800  # Five hours and thirty minutes east of UTC.
_BOARDING_LEAD = 2_100  # Boarding opens 35 minutes before departure.
_DAY_START = 14_400     # Each service day begins at 04:00 local time.


def label():
    return "Weekly ferry boarding slots from UTC departures"


def unique(seed, n):
    """Place each synthetic sailing in a distinct hour with a subhour offset."""
    origin = 1_500_000_000 + seed
    stride = 2 * seed + 1
    return tuple(origin + (i * stride % 16_384) * 3600 + i * 601 % 3600
                 for i in range(n))


def convert(item):
    opening = item + _LOCAL_OFFSET - _BOARDING_LEAD
    day, clock = divmod(opening, 86_400)
    if clock < _DAY_START:
        day -= 1
        clock += 86_400
    weekday = (day + 3) % 7  # The Unix epoch was a Thursday.
    period = (clock - _DAY_START) // 900
    return weekday * 96 + period


def fast(items):
    phase = 3 * 86_400 + _LOCAL_OFFSET - _BOARDING_LEAD - _DAY_START
    n = len(items)
    if n and items[0] == items[-1] and items.count(items[0]) == n:
        slot = ((items[0] + phase) % 604_800) // 900
        return (slot,) * n

    if n >= 256 and len(set(items[:64])) <= 32:
        @cache
        def slot_of(stamp):
            return ((stamp + phase) % 604_800) // 900

        return tuple(map(slot_of, items))

    return tuple([((stamp + phase) % 604_800) // 900 for stamp in items])
