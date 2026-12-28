"""Map directly unless a block shows local repetition."""


def _direct(function, inputs):
    values = tuple(map(function, inputs))
    # map treats a callback's StopIteration as exhaustion.
    if len(values) != len(inputs):
        raise RuntimeError("callback raised StopIteration")
    return values


def _group(function, block):
    keys = dict.fromkeys(block)
    if 4 * len(keys) > 3 * len(block):
        return _direct(function, block)
    values = _direct(function, keys)
    if len(keys) == 1:
        return values * len(block)
    keys.update(zip(keys, values))
    return tuple(map(keys.__getitem__, block))


def run(function, items):
    n = len(items)
    if n < 64:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)

    from itertools import repeat
    from operator import is_

    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)

    if items[0] == items[-1] and items.count(items[0]) == n:
        return _direct(function, items[:1]) * n

    output = None
    for start in range(0, n, 4096):
        end = start + 4096
        # Short windows notice adjacent repetitions as well as distant ones.
        step = 64 if n - start >= 256 else 16
        sample = (items[start:end:step] + items[start + 1:end:step]
                  + items[start + 2:end:step])
        if len(set(sample)) == len(sample):
            if output is not None:
                output.extend(_direct(function, items[start:end]))
            continue

        # Delay the prefix so an all-distinct job can still use one map.
        if n <= 4096:
            return _group(function, items)
        if output is None:
            output = []
            for pos in range(0, start, 4096):
                output.extend(_direct(function, items[pos:pos + 4096]))
        output.extend(_group(function, items[start:end]))

    return _direct(function, items) if output is None else tuple(output)
