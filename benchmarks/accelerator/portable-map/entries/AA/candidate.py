"""First-batch map with exact type checks and local period detection."""


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("map callback raised StopIteration")
    return result


def _block(function, items, known):
    n = len(items)
    if n < 32:
        return _direct(function, items)

    # A repeated start suggests a period. Two singleton ends suggest direct map.
    first = items[0]
    try:
        p = items.index(first, 1)
    except ValueError:
        p = n
    if p == n and items.count(items[-1]) == 1:
        return _direct(function, items)

    base = items
    if 2 * p <= n and items[-1] == items[(n - 1) % p]:
        if p == 1:
            if items.count(first) == n:
                base = items[:1]
        elif items[p:] == items[:-p]:
            base = items[:p]

    if len(known) + len(base) > 3072:
        known.clear()
    distinct = dict.fromkeys(base)
    if len(base) == n and 2 * len(distinct) > n:
        return _direct(function, items)
    for value in distinct:
        if value not in known:
            try:
                known[value] = function(value)
            except StopIteration as error:
                raise RuntimeError("map callback raised StopIteration") from error

    pattern = tuple(map(known.__getitem__, base))
    if len(base) == n:
        return pattern
    copies, tail = divmod(n, len(base))
    return pattern * copies + pattern[:tail]


def run(function, items):
    n = len(items)
    if n < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for other in map(type, items):
        if other is not kind:
            return _direct(function, items)

    if n <= 1024:
        return _block(function, items, {})
    result = []
    known = {}
    previous = ()
    for start in range(0, n, 1024):
        part = items[start:start + 1024]
        if part != previous:
            reply = _block(function, part, known)
            previous = part
        result.extend(reply)
    return tuple(result)
