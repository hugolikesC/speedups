"""Block-local map selection with a bounded dictionary and exact block replay."""


def _direct(function, keys):
    values = tuple(map(function, keys))
    if len(values) != len(keys):
        raise RuntimeError("callback raised StopIteration")
    return values


def _block(function, part, cache):
    n = len(part)
    if cache and part[0] in cache:
        try:
            return tuple(map(cache.__getitem__, part))
        except KeyError:
            pass

    # A short repeating pattern can bypass both hashing and per-position calls.
    try:
        width = part.index(part[0], 1, n // 2 + 1)
    except ValueError:
        width = 0
    if width and part[-1] == part[-1 - width] and part[width:] == part[:-width]:
        cycle = _direct(function, part[:width])
        copies, tail = divmod(n, width)
        return cycle * copies + cycle[:tail]

    # Let distinct traffic pass without displacing an earlier working set.
    step = max(2, (n + 23) // 24)
    sample = part[::step] + part[1::step]
    if len(set(sample)) == len(sample) and not (cache and any(x in cache for x in sample)):
        return _direct(function, part)

    keys = dict.fromkeys(part)
    missing = tuple(x for x in keys if x not in cache) if cache else keys
    if 4 * len(missing) > 3 * n:
        return _direct(function, part)
    if len(cache) + len(missing) > 3072:
        retained = {x: cache[x] for x in keys if x in cache}
        cache.clear()
        cache.update(retained)
    cache.update(zip(missing, _direct(function, missing)))
    return tuple(map(cache.__getitem__, part))


def run(function, items):
    n = len(items)
    if n < 48:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    if n <= 1024:
        return _block(function, items, {})
    cache = {}
    previous = ()
    out = []
    for start in range(0, n, 1024):
        part = items[start:start + 1024]
        if part != previous:
            previous = part
            values = _block(function, part, cache)
        out.extend(values)
    return tuple(out)
