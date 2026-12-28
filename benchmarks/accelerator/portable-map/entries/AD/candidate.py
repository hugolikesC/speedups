"""Bound the working set and reconsider reuse in each part of a batch."""


def _direct(function, items):
    values = tuple(map(function, items))
    # map treats StopIteration from the function as an early end of input.
    if len(values) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return values


def _part(function, block, kind, table):
    n = len(block)
    if table and block[0] in table:
        try:
            return tuple(map(table.__getitem__, block))
        except KeyError:
            pass  # No callback has run during this lookup.
    if n < 32:
        return _direct(function, block)
    if block[0] == block[-1] and block.count(block[0]) == n:
        return (function(block[0]),) * n

    if n >= 128:
        # A contiguous prefix plus a stride catches many periodic streams.
        sample = block[:32] + block[32::32]
        seen = set(sample)
        if len(seen) == len(sample):
            return _direct(function, block)
        if kind is int and len(seen) > 8 and 4 * len(set(map(hash, seen))) < len(seen):
            return _direct(function, block)

    keys = dict.fromkeys(block)
    if 4 * len(keys) > 3 * n:
        return _direct(function, block)
    if len(table) + len(keys) > 2048:
        table.clear()
    for key in keys:
        if key not in table:
            table[key] = function(key)
    return tuple(map(table.__getitem__, block))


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
            return _part(function, items, kind, {})
        table = {}
        previous = ()
        result = []
        for start in range(0, n, 2048):
            block = items[start:start + 2048]
            if block != previous:
                values = _part(function, block, kind, table)
                previous = block
            result.extend(values)
        return tuple(result)
    except StopIteration as exc:
        raise RuntimeError("callback raised StopIteration") from exc
