"""A first-batch map with a bounded working set and no retained state."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _block(function, part, saved):
    n = len(part)
    if n >= 128 and (saved is None or part[0] not in saved):
        prefix = dict.fromkeys(part[:32])
        if len(prefix) <= 16 and saved is None:
            # Only a contiguous prefix can be evaluated before later misses.
            saved = prefix
            for key in saved:
                saved[key] = function(key)
        elif len(prefix) == 32:
            sample = part[:32] + part[n // 2:n // 2 + 16] + part[-16:]
            if len(set(sample)) == 64 and (saved is None or saved.keys().isdisjoint(sample)):
                return _direct(function, part), None

    if saved is not None:
        try:
            return tuple(map(saved.__getitem__, part)), saved
        except KeyError:
            pass
    keys = dict.fromkeys(part)
    if len(keys) == n and saved is None:
        return _direct(function, part), None
    for key in keys:
        keys[key] = saved[key] if saved is not None and key in saved else function(key)
    return tuple(map(keys.__getitem__, part)), keys


def run(function, items):
    n = len(items)
    if not n:
        return ()
    first = items[0]
    try:
        if n == 1:
            return (function(first),)
        kind = type(first)
        if kind is not bytes and kind is not int and kind is not str:
            return _direct(function, items)
        if n == 2:
            second = items[1]
            if type(second) is kind and first == second:
                return (function(first),) * 2
            return function(first), function(second)
        for item in items:
            if type(item) is not kind:
                return _direct(function, items)
        if first == items[-1] and first == items[1] and items.count(first) == n:
            return (function(first),) * n
        if n == 3:
            return function(first), function(items[1]), function(items[2])
        if n < 10:
            return _direct(function, items)
        if n <= 2048:
            return _block(function, items, None)[0]

        output = []
        previous = saved = None
        for start in range(0, n, 2048):
            part = items[start:start + 2048]
            if part != previous:
                values, saved = _block(function, part, saved)
                previous = part
            output.extend(values)
        return tuple(output)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
