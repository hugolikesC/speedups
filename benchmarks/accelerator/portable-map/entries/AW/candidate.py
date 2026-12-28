"""A type gate followed by independent, bounded local map decisions."""


def _apply(function, values):
    answer = tuple(map(function, values))
    if len(answer) != len(values):
        raise RuntimeError("map callback raised StopIteration")
    return answer


def _region(function, items):
    n = len(items)
    if n < 16:
        return _apply(function, items)

    # A recurrence only proposes a period. Verify the entire region.
    first = items[0]
    if first == items[1]:
        if first == items[-1] and items.count(first) == n:
            return _apply(function, items[:1]) * n
    elif first in items[2:65]:
        p = items.index(first, 2)
        if 3 * p <= n and items[p:] == items[:-p]:
            cycles, tail = divmod(n, p)
            values = _apply(function, items[:p])
            return values * cycles + values[:tail]

    # A sparse sample can decline reuse but never authorizes a hit.
    if n >= 512:
        sample = items[::4]
        if len(set(sample)) == len(sample):
            return _apply(function, items)
    table = dict.fromkeys(items)
    if 4 * len(table) >= 3 * n:
        return _apply(function, items)
    answers = _apply(function, table)
    table.update(zip(table, answers))
    return tuple(map(table.__getitem__, items))


def run(function, items):
    n = len(items)
    if n < 16:
        return _apply(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _apply(function, items)
    if type(items[-1]) is not kind:
        return _apply(function, items)
    # Even comparing classes for equality could run a metaclass method.
    for actual in map(type, items):
        if actual is not kind:
            return _apply(function, items)

    if n <= 4096:
        return _region(function, items)
    output = []
    previous = None
    for start in range(0, n, 4096):
        block = items[start:start + 4096]
        if block != previous:
            result = _region(function, block)
            previous = block
        output.extend(result)
    return tuple(output)
