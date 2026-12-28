"""A call-local map with a direct path and two bounded windows of reuse."""


def _direct(function, items):
    result = tuple(map(function, items))
    # map treats StopIteration from a callback like exhaustion of its input.
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def _block(function, items, previous):
    n = len(items)
    first = items[0]
    if previous and first == items[-1] and items.count(first) == n:
        value = previous[first] if first in previous else function(first)
        return (value,) * n, {first: value}

    if n > 512:
        # Spread the sample across the block and include a contiguous tail.
        probe = items[:-64:(n + 95) // 96] + items[-64:]
        if len(set(probe)) == len(probe):
            if not previous or previous.keys().isdisjoint(probe):
                return _direct(function, items), None

    table = dict.fromkeys(items)
    if not previous:
        if len(table) == n:
            return _direct(function, items), None
        for key in table:
            table[key] = function(key)
    else:
        for key in table:
            table[key] = previous[key] if key in previous else function(key)
    return tuple(map(table.__getitem__, items)), table


def run(function, items):
    """Map a pure callback in order, sharing results for eligible values only."""
    n = len(items)
    try:
        if n == 0:
            return ()
        if n == 1:
            return (function(items[0]),)
        if n == 2:
            return function(items[0]), function(items[1])
        if n < 6:
            return _direct(function, items)

        kind = type(items[0])
        if kind is not str and kind is not bytes and kind is not int:
            return _direct(function, items)
        for item in items:
            if type(item) is not kind:
                return _direct(function, items)

        if items[0] == items[-1] and items.count(items[0]) == n:
            return (function(items[0]),) * n
        if n <= 4096:
            return _block(function, items, None)[0]
        results = []
        previous = None
        for start in range(0, n, 2048):
            part, previous = _block(function, items[start:start + 2048], previous)
            results.extend(part)
        return tuple(results)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
