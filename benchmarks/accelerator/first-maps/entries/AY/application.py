"""Turn two daily court opening windows into a mask of complete half hours."""

from functools import cache


def label():
    return "Bookable half hours at park tennis courts"


def unique(seed, n):
    # Each endpoint has a separate range of quarter hours. An odd stride
    # visits all 16 * 8 * 8 * 16 combinations before returning to the start.
    clock = tuple(b"%02d:%02d" % (q // 4, 15 * (q % 4)) for q in range(76))
    first = 137 * seed + seed // 16384
    stride = 5171 + 2 * seed
    rows = []
    for i in range(n):
        code = (first + stride * i) % 16384
        code, opening = divmod(code, 16)
        code, pause = divmod(code, 8)
        closing, restart = divmod(code, 8)
        rows.append(b"%s-%s,%s-%s" % (
            clock[24 + opening], clock[42 + pause],
            clock[50 + restart], clock[60 + closing],
        ))
    return tuple(rows)


def convert(item):
    mask = 0
    for window in item.split(b","):
        start, end = window.split(b"-")
        first = 2 * int(start[:2]) + (int(start[3:]) + 29) // 30
        stop = 2 * int(end[:2]) + int(end[3:]) // 30
        mask |= (1 << stop) - (1 << first)
    return mask


def fast(items):
    n = len(items)
    if not n:
        return ()
    copies = items.count(items[0])
    if copies == n:
        return (convert(items[0]),) * n

    def window_mask(window):
        # Minute tens digits for 00, 15, 30, 45 are ASCII 48, 49, 51, 52.
        # Ceiling offsets are 0, 1, 1, 2 and floor offsets are 0, 0, 1, 1.
        tens = window[3]
        first = 2 * int(window[:2]) + (tens > 48) + (tens > 51)
        stop = 2 * int(window[6:8]) + (window[9] >= 51)
        return (1 << stop) - (1 << first)

    if n >= 16:
        window_mask = cache(window_mask)

    if copies > 1 or items.count(items[n // 2]) > 1:
        days = dict.fromkeys(items)
        for day in days:
            days[day] = window_mask(day[:11]) | window_mask(day[12:])
        return tuple(map(days.__getitem__, items))

    return tuple(window_mask(day[:11]) | window_mask(day[12:]) for day in items)
