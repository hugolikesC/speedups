"""Map new blocks directly and gather recurring results by exact key."""


def _direct(function, keys):
    result = tuple(map(function, keys))
    # A callback raising StopIteration can silently truncate map.
    if len(result) != len(keys):
        raise RuntimeError("map callback raised StopIteration")
    return result


def _block(function, block, table, filterfalse, itemgetter):
    n = len(block)
    width = min(96, n // 4)
    first = block[0]
    window = block[1:width + 1]
    if first in window:
        period = window.index(first) + 1
        if block[period:] == block[:-period]:
            block = block[:period]
    elif (block[n // 2] not in window
          and block[-1] not in block[n - width - 1:n - 1]
          and (not table or first not in table)):
        return _direct(function, block)

    keys = dict.fromkeys(block)
    missing = tuple(filterfalse(table.__contains__, keys)) if table else keys
    # Leave space for the previous and current blocks alongside the table.
    if len(table) + len(missing) > 3072:
        table.clear()
        missing = keys
    fresh = _direct(function, missing) if missing else ()
    if fresh:
        table.update(zip(missing, fresh))
    if len(block) == 1:
        return (table[first],) * n
    values = fresh if len(fresh) == len(block) else itemgetter(*block)(table)
    if len(block) == n:
        return values
    cycles, tail = divmod(n, len(block))
    return values * cycles + values[:tail]


def run(function, items):
    n = len(items)
    if n < 64:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not int and kind is not str and kind is not bytes:
        return _direct(function, items)

    from itertools import filterfalse, repeat
    from operator import is_, itemgetter

    if not all(map(is_, map(type, items), repeat(kind))):
        return _direct(function, items)
    if items[0] == items[1] == items[-1] and items.count(items[0]) == n:
        return _direct(function, items[:1]) * n

    table = {}
    if n <= 512:
        return _block(function, items, table, filterfalse, itemgetter)
    out = []
    previous = ()
    for start in range(0, n, 512):
        block = items[start:start + 512]
        if block != previous:
            values = _block(function, block, table, filterfalse, itemgetter)
            previous = block
        out.extend(values)
    return tuple(out)
