"""Print a service weekday and departure time for a weekly transit board."""

from operator import itemgetter


_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def label():
    return "Transit departures with a 3 am service day boundary"


def unique(seed, n):
    # Two lines each run every 15 minutes, with staggered departures.
    first = 5 * 3600 + (seed * 947) % (1 << 30)
    gap = 300 + (seed * 47) % 301
    return tuple(first + (i // 2) * 900 + (i % 2) * gap for i in range(n))


def convert(item):
    day, seconds = divmod(item, 86400)
    hour, rest = divmod(seconds, 3600)
    if hour < 3:
        day -= 1
        hour += 24
    return f"{_DAYS[day % 7]} {hour:02d}:{rest // 60:02d}"


def fast(items):
    n = len(items)
    if n and items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    # A repeated prefix only influences whether to pay for an exact dictionary.
    collapse = n >= 24 and len(set(items[:24])) <= 18
    keys = dict.fromkeys(items) if collapse else items
    if len(keys) < 24:
        result = tuple(map(convert, keys))
    else:
        pairs = tuple(a + b for a in "012345" for b in "0123456789")
        hours = tuple(" " + hh + ":" for hh in pairs[3:27])
        if len(keys) < 168:
            result = tuple(_DAYS[((t - 10800) // 86400) % 7]
                           + hours[(t // 3600 - 3) % 24] + pairs[t // 60 % 60]
                           for t in keys)
        else:
            prefixes = tuple(day + hh for day in _DAYS for hh in hours)
            result = tuple(prefixes[(t // 3600 - 3) % 168] + pairs[t // 60 % 60]
                           for t in keys)
    if collapse:
        return itemgetter(*items)(dict(zip(keys, result)))
    return result
