"""One-call map with ordered bulk lookup on repetitive blocks."""


def _direct(function, items):
    values = tuple(map(function, items))
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _block(function, block, table, itemgetter, filterfalse):
    n = len(block)
    if n == 1:
        if block[0] in table:
            return (table[block[0]],)
        return _direct(function, block)

    gather = itemgetter(*block)
    if table:
        try:
            return gather(table)
        except KeyError:
            pass

    # Sample both ends and the interior before indexing a large cold block.
    if n >= 512:
        sample = block[:24] + block[24:-24:n // 64] + block[-24:]
        if len(set(sample)) == len(sample) and table.keys().isdisjoint(sample):
            return _direct(function, block)

    keys = dict.fromkeys(block)
    missing = tuple(filterfalse(table.__contains__, keys)) if table else keys
    if 4 * len(missing) > 3 * n:
        return _direct(function, block)
    if len(table) + len(missing) > 4096:
        # Keep the values needed now without evaluating a cached key again.
        retained = {key: table[key] for key in keys if key in table}
        table.clear()
        table.update(retained)

    target = len(table) + len(missing)
    table.update(zip(missing, map(function, missing)))
    if len(table) != target:
        raise RuntimeError("callback raised StopIteration")
    return gather(table)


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

    if items[0] == items[-1] == items[n // 2] and items.count(items[0]) == n:
        return _direct(function, items[:1]) * n

    table = {}
    if n <= 2048:
        return _block(function, items, table, itemgetter, filterfalse)

    output = []
    for start in range(0, n, 2048):
        block = items[start:start + 2048]
        output.extend(_block(function, block, table, itemgetter, filterfalse))
    return tuple(output)
