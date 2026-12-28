"""Map a batch using bounded, local reuse and native tuple reconstruction."""


def _direct(function, items):
    values = tuple(map(function, items))
    # map treats StopIteration from a callback as the end of its input.
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _block(function, items, previous):
    n = len(items)
    first = items[0]
    if first == items[-1] and items.count(first) == n:
        value = previous[first] if first in previous else function(first)
        return (value,) * n, {first: value}

    if previous:
        try:
            return tuple(map(previous.__getitem__, items)), previous
        except KeyError:
            # No callback ran during this attempt. A missing key needs work.
            pass

    if n >= 128:
        sample = items[::8]
        if len(set(sample)) == len(sample):
            return _direct(function, items), {}

    table = dict.fromkeys(items)
    if len(table) * 8 >= n * 7:
        return _direct(function, items), {}

    for key in table:
        table[key] = previous[key] if key in previous else function(key)
    return tuple(map(table.__getitem__, items)), table


def run(function, items):
    n = len(items)
    if n < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    try:
        if n <= 2048:
            return _block(function, items, {})[0]
        if items[0] == items[-1] == items[n // 2] and items.count(items[0]) == n:
            return (function(items[0]),) * n

        result = []
        previous = row = ()
        table = {}
        for start in range(0, n, 2048):
            block = items[start:start + 2048]
            if block != previous:
                row, table = _block(function, block, table)
                previous = block
            result.extend(row)
        return tuple(result)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
