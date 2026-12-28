"""Map fresh stretches directly and share work in locally repeating ones."""


def _checked(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def _gap(items, lo, hi):
    # Search by equality so a fresh text key need not be hashed.
    size = hi - lo
    first = lo + size // 8
    try:
        return items.index(items[first], first + 1, first + 1 + size // 2) - first
    except ValueError:
        pass
    last = hi - 1 - size // 8
    try:
        return last - items.index(items[last], last - size // 4, last)
    except ValueError:
        return 0


def run(function, items):
    n = len(items)
    if n < 64:
        return _checked(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _checked(function, items)
    for key in items:
        if type(key) is not kind:
            return _checked(function, items)

    width = 512
    done = 0
    for lo in range(0, n, width):
        hi = min(lo + width, n)
        copy = (lo and items[lo] == items[lo - width]
                and items[lo:hi] == items[lo - width:hi - width])
        gap = 0 if copy else _gap(items, lo, hi)
        if not copy and not gap:
            continue
        if not done:
            from itertools import filterfalse
            out = []
            saved = {}
        for offset in range(done, lo, width):
            out.extend(_checked(function, items[offset:offset + width]))
        if copy:
            out.extend(out[lo - width:hi - width])
        else:
            block = items[lo:hi]
            # A sampled gap only suggests a period. Check every overlap.
            if block[gap:] != block[:-gap]:
                gap = len(block)
            unit = block[:gap]
            if len(saved) + gap > 4096:
                saved.clear()
            new = dict.fromkeys(unit)
            if saved:
                new = tuple(filterfalse(saved.__contains__, new))
            if new:
                saved.update(zip(new, _checked(function, new)))
            values = tuple(map(saved.__getitem__, unit))
            count, tail = divmod(len(block), gap)
            out.extend(values * count)
            out.extend(values[:tail])
        done = hi

    if not done:
        return _checked(function, items)
    for offset in range(done, n, width):
        out.extend(_checked(function, items[offset:offset + width]))
    return tuple(out)
